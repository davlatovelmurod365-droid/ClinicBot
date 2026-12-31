
import logging
import uuid
from urllib.parse import urlsplit

import psycopg
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from config import BASE_DIR, SECRET_KEY, SESSION_HTTPS_ONLY
from auth import get_admin_by_id
from logging_setup import setup_audit_log, setup_logging
from web_templates import templates


from routers.auth import router as auth_router
from routers.dashboard import router as dashboard_router
from routers.clinics import router as clinics_router
from routers.specialties import router as specialties_router
from routers.doctors import router as doctors_router
from routers.diagnostics import router as diagnostics_router
from routers.laboratory import router as laboratory_router
from routers.treatment import router as treatment_router
from routers.operations import router as operations_router
from routers.patients import router as patients_router
from routers.patient_results import router as patient_results_router
from routers.appointments import router as appointments_router
from routers.admins import router as admins_router
from routers.clinic_settings import router as clinic_settings_router


setup_logging("panel")
setup_audit_log()

logger = logging.getLogger(__name__)
audit = logging.getLogger("audit")

# API hujjatlari (/docs) hammaga ochiq bo'lmasligi uchun o'chirilgan.
app = FastAPI(
    title="ClinicBot Admin Panel",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


@app.get("/test")
def test_page():
    return {"status": "ok"}


# =========================
# ADMIN SECURITY MIDDLEWARE
# =========================

@app.middleware("http")
async def admin_security_middleware(request, call_next):

    path = request.url.path

    public_paths = [
        "/login",
        "/logout",
    ]

    if (
        path in public_paths
        or path.startswith("/static/")
    ):
        return await call_next(request)

    admin_id = request.session.get("admin_id")

    if not admin_id:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    try:
        admin = get_admin_by_id(admin_id)

    except Exception as e:
        logger.error("Admin tekshirishda DB xatosi: %s", type(e).__name__)

        return error_page(request, 503, DB_DOWN_MESSAGE)

    if not admin or not admin[6]:
        request.session.clear()

        return RedirectResponse(
            url="/login",
            status_code=303
        )

    # Sessiondagi eski ma'lumotlarni yangilash
    request.session["admin_id"] = admin[0]
    request.session["clinic_id"] = admin[1]
    request.session["admin_name"] = admin[2]
    request.session["username"] = admin[3]
    request.session["role"] = admin[5]

    # Joriy admin ma'lumotlarini requestga biriktirish
    request.state.admin = admin

    response = await call_next(request)

    # Harakatlar jurnali: kim, qachon, qaysi yozuvda nima qildi.
    # Formadagi qiymatlar (bemor ma'lumoti, parol) yozilmaydi.
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        audit.info(
            "admin_id=%s login=%s klinika=%s %s natija=%s",
            admin[0], admin[3], admin[1] or "platforma",
            path, response.status_code,
        )

    return response


# =========================
# CSRF HIMOYASI VA XAVFSIZLIK SARLAVHALARI
# =========================

def is_same_site_request(request):
    """
    Forma aynan shu saytdan yuborilganini tekshiradi (CSRF himoyasi).
    Brauzer POST so'rovida Origin sarlavhasini o'zi qo'shadi va
    begona sayt uni soxtalashtira olmaydi.
    """
    source = request.headers.get("origin") or request.headers.get("referer")

    if not source:
        return False

    return urlsplit(source).netloc == request.headers.get("host")


@app.middleware("http")
async def request_guard_middleware(request, call_next):

    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and not is_same_site_request(request)
    ):
        logger.warning("Begona saytdan so'rov rad etildi: %s", request.url.path)
        response = PlainTextResponse(
            "So'rov rad etildi: u boshqa saytdan yuborilgan.",
            status_code=403
        )
    else:
        response = await call_next(request)

    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"

    # Bemor ma'lumotlari brauzer keshida qolmasligi uchun
    if not request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"

    return response


# =========================
# XATOLIK SAHIFALARI
# =========================

DB_DOWN_MESSAGE = (
    "Ma'lumotlar bazasi vaqtincha ishlamayapti. Birozdan keyin urinib ko'ring."
)


def error_page(request, status_code, message):
    return templates.TemplateResponse(
        request=request,
        name="error.html",
        context={
            "title": "Xatolik",
            "status_code": status_code,
            "message": message,
        },
        status_code=status_code
    )


@app.exception_handler(StarletteHTTPException)
async def http_error(request, error):
    message = error.detail

    if error.status_code == 404 and message == "Not Found":
        message = "Sahifa topilmadi."

    return error_page(request, error.status_code, message)


@app.exception_handler(RequestValidationError)
async def form_error(request, error):
    return error_page(
        request, 422, "Formadagi ma'lumotlar to'liq yoki to'g'ri emas."
    )


@app.exception_handler(psycopg.DataError)
async def data_error(request, error):
    return error_page(
        request, 400, "Kiritilgan ma'lumot formati noto'g'ri (masalan, sana yoki son)."
    )


@app.exception_handler(psycopg.errors.UniqueViolation)
async def duplicate_error(request, error):
    return error_page(request, 409, "Bunday yozuv allaqachon mavjud.")


@app.exception_handler(psycopg.errors.ForeignKeyViolation)
async def related_error(request, error):
    return error_page(
        request, 409,
        "Amal bajarilmadi: bu yozuvga boshqa ma'lumotlar bog'langan "
        "yoki tanlangan klinika mavjud emas."
    )


@app.exception_handler(psycopg.OperationalError)
async def database_down_error(request, error):
    logger.error("Bazaga ulanib bo'lmadi: %s", request.url.path)
    return error_page(request, 503, DB_DOWN_MESSAGE)


@app.exception_handler(Exception)
async def unexpected_error(request, error):
    """
    Kutilmagan xato: foydalanuvchi faqat xato raqamini ko'radi,
    to'liq tafsilot shu raqam bilan logs/panel.log ga yoziladi.
    """
    code = uuid.uuid4().hex[:8]
    logger.error(
        "Xato raqami %s: %s %s", code, request.method, request.url.path,
        exc_info=error,
    )
    return error_page(
        request, 500,
        f"Kutilmagan xato yuz berdi. Xato raqami: {code}. "
        "Uni platforma administratoriga ayting."
    )


# =========================
# SESSION MIDDLEWARE
# =========================

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    same_site="lax",
    https_only=SESSION_HTTPS_ONLY,
)


# =========================
# STATIC FILES
# =========================

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)


# =========================
# ROUTERS
# =========================

app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(clinics_router)
app.include_router(specialties_router)
app.include_router(doctors_router)
app.include_router(diagnostics_router)
app.include_router(laboratory_router)
app.include_router(treatment_router)
app.include_router(operations_router)
app.include_router(patients_router)
app.include_router(patient_results_router)
app.include_router(appointments_router)
app.include_router(admins_router)
app.include_router(clinic_settings_router)
