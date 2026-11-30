
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, JSONResponse
from starlette.middleware.sessions import SessionMiddleware

from config import SECRET_KEY
from auth import get_admin_by_id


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
from routers.admins import router as admins_router
from routers.clinic_settings import router as clinic_settings_router


app = FastAPI(title="ClinicBot Admin Panel")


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
        "/docs",
        "/redoc",
        "/openapi.json",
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
        print(f"Admin tekshirishda DB xatosi: {e}")

        return JSONResponse(
            status_code=503,
            content={
                "detail": "Ma'lumotlar bazasi vaqtincha ishlamayapti."
            }
        )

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

    return await call_next(request)


# =========================
# SESSION MIDDLEWARE
# =========================

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    same_site="lax",
    https_only=False,
)


# =========================
# STATIC FILES
# =========================

app.mount(
    "/static",
    StaticFiles(directory="static"),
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
app.include_router(admins_router)
app.include_router(clinic_settings_router)
