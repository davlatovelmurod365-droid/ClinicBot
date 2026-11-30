
from fastapi import APIRouter, Form, Depends
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates
from auth import require_platform_admin, hash_password

from repositories.admins_repository import (
    get_all_admins,
    get_admin_by_id,
    create_admin,
    update_admin,
    delete_admin,
    username_exists,
)

from repositories.clinic_repository import get_all_clinics


# Faqat Platform Admin foydalanishi mumkin
router = APIRouter(
    dependencies=[Depends(require_platform_admin)]
)


# =========================
# YORDAMCHI FUNKSIYALAR
# =========================

def get_clinics():
    _, clinics = get_all_clinics()
    return clinics


def clinic_exists(clinic_id, clinics):
    if clinic_id is None:
        return False

    return any(clinic[0] == clinic_id for clinic in clinics)


def parse_clinic_id(value):
    value = (value or "").strip()

    if not value:
        return None

    try:
        clinic_id = int(value)
    except (ValueError, TypeError):
        raise ValueError("Klinika ID noto'g'ri kiritilgan!")

    if clinic_id <= 0:
        raise ValueError("Klinika ID musbat son bo'lishi kerak!")

    return clinic_id


def render_admin_add(request: Request, error=None, status_code=200):
    clinics = get_clinics()

    return templates.TemplateResponse(
        request=request,
        name="admin_add.html",
        context={
            "clinics": clinics,
            "error": error,
        },
        status_code=status_code
    )


def render_admin_edit(request: Request, admin, error=None, status_code=200):
    clinics = get_clinics()

    return templates.TemplateResponse(
        request=request,
        name="admin_edit.html",
        context={
            "admin": admin,
            "clinics": clinics,
            "error": error,
        },
        status_code=status_code
    )


# =========================
# 1. ADMINLAR RO'YXATI
# =========================

@router.get("/admins")
def admins_page(request: Request):
    columns, rows = get_all_admins()

    return templates.TemplateResponse(
        request=request,
        name="admins.html",
        context={
            "columns": columns,
            "rows": rows,
        }
    )


# =========================
# 2. ADMIN QO'SHISH SAHIFASI
# =========================

@router.get("/admins/add")
def admin_add_page(request: Request):
    return render_admin_add(request)


# =========================
# 3. YANGI ADMIN YARATISH
# =========================

@router.post("/admins/add")
def admin_add(
    request: Request,
    clinic_id: str = Form(""),
    full_name: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    phone: str = Form(""),
    is_active: bool = Form(False),
):
    full_name = full_name.strip()
    username = username.strip()
    phone = phone.strip() or None

    if not full_name or not username or not password:
        return render_admin_add(
            request,
            "Barcha majburiy maydonlarni to'ldiring!",
            400
        )

    if len(password) < 8:
        return render_admin_add(
            request,
            "Parol kamida 8 ta belgidan iborat bo'lishi kerak!",
            400
        )

    if username_exists(username):
        return render_admin_add(
            request,
            "Bu login allaqachon mavjud!",
            400
        )

    if role not in ("platform_admin", "clinic_admin"):
        return render_admin_add(
            request,
            "Admin roli noto'g'ri!",
            400
        )

    try:
        clinic_id = parse_clinic_id(clinic_id)
    except ValueError as error:
        return render_admin_add(request, str(error), 400)

    if role == "platform_admin":
        clinic_id = None

    elif role == "clinic_admin":
        if clinic_id is None:
            return render_admin_add(
                request,
                "Clinic Admin uchun klinika tanlash shart!",
                400
            )

        clinics = get_clinics()

        if not clinic_exists(clinic_id, clinics):
            return render_admin_add(
                request,
                "Tanlangan klinika mavjud emas!",
                400
            )

    password_hash = hash_password(password)

    create_admin(
        clinic_id=clinic_id,
        full_name=full_name,
        username=username,
        password_hash=password_hash,
        role=role,
        phone=phone,
        is_active=is_active,
    )

    return RedirectResponse(
        url="/admins",
        status_code=303
    )


# =========================
# 4. ADMIN TAHRIRLASH SAHIFASI
# =========================

@router.get("/admins/{admin_id}/edit")
def admin_edit_page(request: Request, admin_id: int):
    admin = get_admin_by_id(admin_id)

    if admin is None:
        return RedirectResponse(
            url="/admins",
            status_code=303
        )

    return render_admin_edit(request, admin)


# =========================
# 5. ADMINNI TAHRIRLASH
# =========================

@router.post("/admins/{admin_id}/edit")
def admin_edit(
    request: Request,
    admin_id: int,
    clinic_id: str = Form(""),
    full_name: str = Form(...),
    username: str = Form(...),
    role: str = Form(...),
    phone: str = Form(""),
    is_active: bool = Form(False),
    password: str = Form(""),
):
    admin = get_admin_by_id(admin_id)

    if admin is None:
        return RedirectResponse(
            url="/admins",
            status_code=303
        )

    full_name = full_name.strip()
    username = username.strip()
    phone = phone.strip() or None
    password = password.strip()

    if not full_name or not username:
        return render_admin_edit(
            request,
            admin,
            "Ism-familiya va login majburiy!",
            400
        )

    if username_exists(username, exclude_admin_id=admin_id):
        return render_admin_edit(
            request,
            admin,
            "Bu login boshqa admin tomonidan ishlatilmoqda!",
            400
        )

    if role not in ("platform_admin", "clinic_admin"):
        return render_admin_edit(
            request,
            admin,
            "Admin roli noto'g'ri!",
            400
        )

    try:
        clinic_id = parse_clinic_id(clinic_id)
    except ValueError as error:
        return render_admin_edit(request, admin, str(error), 400)

    if role == "platform_admin":
        clinic_id = None

    elif role == "clinic_admin":
        if clinic_id is None:
            return render_admin_edit(
                request,
                admin,
                "Clinic Admin uchun klinika tanlash shart!",
                400
            )

        clinics = get_clinics()

        if not clinic_exists(clinic_id, clinics):
            return render_admin_edit(
                request,
                admin,
                "Tanlangan klinika mavjud emas!",
                400
            )

    current_admin_id = request.session.get("admin_id")

    # O'z akkauntini deaktiv qilish mumkin emas
    if current_admin_id == admin_id and not is_active:
        return render_admin_edit(
            request,
            admin,
            "O'z akkauntingizni deaktiv qila olmaysiz!",
            400
        )

    # O'z Platform Admin rolini o'zgartirish mumkin emas
    if current_admin_id == admin_id and role != "platform_admin":
        return render_admin_edit(
            request,
            admin,
            "O'z Platform Admin rolingizni o'zgartira olmaysiz!",
            400
        )

    password_hash = None

    if password:
        if len(password) < 8:
            return render_admin_edit(
                request,
                admin,
                "Yangi parol kamida 8 ta belgidan iborat bo'lishi kerak!",
                400
            )

        password_hash = hash_password(password)

    try:
        update_admin(
            admin_id=admin_id,
            clinic_id=clinic_id,
            full_name=full_name,
            username=username,
            role=role,
            phone=phone,
            is_active=is_active,
            password_hash=password_hash,
        )
    except ValueError as error:
        return render_admin_edit(
            request,
            admin,
            str(error),
            400
        )

    return RedirectResponse(
        url="/admins",
        status_code=303
    )


# =========================
# 6. ADMINNI O'CHIRISH
# =========================

@router.post("/admins/{admin_id}/delete")
def admin_delete(request: Request, admin_id: int):
    current_admin_id = request.session.get("admin_id")

    # O'zini o'chirishga ruxsat yo'q
    if current_admin_id == admin_id:
        return RedirectResponse(
            url="/admins",
            status_code=303
        )

    admin = get_admin_by_id(admin_id)

    if admin is None:
        return RedirectResponse(
            url="/admins",
            status_code=303
        )

    try:
        delete_admin(admin_id)
    except ValueError:
        return RedirectResponse(
            url="/admins",
            status_code=303
        )

    return RedirectResponse(
        url="/admins",
        status_code=303
    )
