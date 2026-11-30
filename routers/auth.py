from fastapi import APIRouter, Form
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates
from auth import authenticate_admin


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
    admin = authenticate_admin(username, password)

    if admin is None:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": "Login yoki parol noto'g'ri!"
            },
            status_code=401
        )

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
# Logout
@router.post("/logout")
def logout(request: Request):
    request.session.clear()

    return RedirectResponse(
        url="/login",
        status_code=303
    )