import logging

from fastapi import APIRouter, Form
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates
from auth import authenticate_admin
import login_guard


audit = logging.getLogger("audit")

router = APIRouter()


# Login sahifasi
@router.get("/login")
def login_page(request: Request):
    if request.session.get("admin_id"):
        return RedirectResponse(
            url="/",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": None}
    )


# Login tekshirish
@router.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    ip = request.client.host if request.client else "?"

    if login_guard.is_blocked(ip, username):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": "Urinishlar juda ko'p. 15 daqiqadan keyin qayta urining."
            },
            status_code=429
        )

    admin = authenticate_admin(username, password)

    if admin is None:
        login_guard.add_failure(ip, username)
        # Login maydoniga adashib parol yozilishi mumkin, shuning uchun
        # kiritilgan qiymat jurnalga tushmaydi.
        audit.info("KIRISH RAD ETILDI ip=%s", ip)

        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": "Login yoki parol noto'g'ri!"
            },
            status_code=401
        )

    login_guard.reset(ip, username)
    audit.info("KIRDI admin_id=%s login=%s ip=%s", admin[0], admin[3], ip)

    # Eski sessionni tozalash
    request.session.clear()

    # Yangi session ma'lumotlari
    request.session["admin_id"] = admin[0]
    request.session["clinic_id"] = admin[1]
    request.session["admin_name"] = admin[2]
    request.session["username"] = admin[3]
    request.session["role"] = admin[5]

    return RedirectResponse(
        url="/",
        status_code=303
    )


# Logout
@router.post("/logout")
def logout(request: Request):
    request.session.clear()

    return RedirectResponse(
        url="/login",
        status_code=303
    )