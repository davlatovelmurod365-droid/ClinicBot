
from fastapi import APIRouter, Depends, Form
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from auth import require_admin
from web_templates import templates

from database import fetch_one

from repositories.clinic_settings_repository import (
    get_clinic_settings,
    get_clinic_bot_settings,
    create_default_bot_settings,
    update_bot_menu_settings,
    save_clinic_bot_token,
    disconnect_clinic_bot,
    is_bot_token_used_by_another_clinic,
    get_clinic_ai_status,
    get_clinic_admin_ai_status,
    update_clinic_admin_ai_status,
)

from repositories.clinic_repository import update_clinic
from services.features import appointments_enabled
from security import check_telegram_token


router = APIRouter(
    dependencies=[Depends(require_admin)]
)


# =========================
# SETTINGS SAHIFASI
# =========================

@router.get("/clinic-settings")
def clinic_settings_page(request: Request):

    clinic_id = request.session.get("clinic_id")
    role = request.session.get("role")

    bot_error = request.query_params.get("bot_error")
    bot_success = request.query_params.get("bot_success")
    ai_error = request.query_params.get("ai_error")
    ai_success = request.query_params.get("ai_success")

    if clinic_id is None:
        return templates.TemplateResponse(
            request=request,
            name="clinic_settings.html",
            context={
                "clinic": None,
                "bot_settings": None,
                "clinic_id": None,
                "role": role,
                "bot_error": bot_error,
                "bot_success": bot_success,
                "ai_error": ai_error,
                "ai_success": ai_success,
                "platform_ai_enabled": False,
                "clinic_ai_enabled": False,
            }
        )

    # Bot sozlamalari mavjudligini tekshirish
    create_default_bot_settings(clinic_id)

    # Klinika ma'lumotlari
    clinic = get_clinic_settings(clinic_id)

    # Bot sozlamalari
    bot_settings = get_clinic_bot_settings(clinic_id)

    # AI sozlamalari
    platform_ai_enabled = get_clinic_ai_status(clinic_id)
    clinic_ai_enabled = get_clinic_admin_ai_status(clinic_id)

    return templates.TemplateResponse(
        request=request,
        name="clinic_settings.html",
        context={
            "clinic": clinic,
            "bot_settings": bot_settings,
            "clinic_id": clinic_id,
            "role": role,
            "bot_error": bot_error,
            "bot_success": bot_success,
            "ai_error": ai_error,
            "ai_success": ai_success,
            "booking_enabled": appointments_enabled(clinic_id),
            "platform_ai_enabled": platform_ai_enabled,
            "clinic_ai_enabled": clinic_ai_enabled,
        }
    )


# =========================
# KLINIKA MA'LUMOTLARINI YANGILASH
# =========================

@router.post("/clinic-settings/update")
def update_clinic_settings(
    request: Request,
    name: str = Form(...),
    phone: str = Form(""),
    address: str = Form(""),
    working_hours: str = Form(""),
    landmark: str = Form(""),
    google_maps_url: str = Form(""),
    yandex_maps_url: str = Form(""),
    latitude: str = Form(""),
    longitude: str = Form(""),
):

    clinic_id = request.session.get("clinic_id")

    if clinic_id is None:
        return RedirectResponse(
            url="/clinic-settings",
            status_code=303
        )

    name = name.strip()

    if not name:
        return RedirectResponse(
            url="/clinic-settings",
            status_code=303
        )

    # Matn maydonlarini tozalash
    phone = phone.strip()
    address = address.strip()
    working_hours = working_hours.strip()
    landmark = landmark.strip()
    google_maps_url = google_maps_url.strip()
    yandex_maps_url = yandex_maps_url.strip()

    # Koordinatalarni tekshirish
    try:
        latitude = float(latitude) if latitude.strip() else None
        longitude = float(longitude) if longitude.strip() else None

    except ValueError:
        return RedirectResponse(
            url="/clinic-settings",
            status_code=303
        )

    # Kenglik va uzunlik chegaralarini tekshirish
    if latitude is not None and not -90 <= latitude <= 90:
        return RedirectResponse(
            url="/clinic-settings",
            status_code=303
        )

    if longitude is not None and not -180 <= longitude <= 180:
        return RedirectResponse(
            url="/clinic-settings",
            status_code=303
        )

    # Faqat sessiondagi klinikani yangilash
    update_clinic(
        clinic_id,
        name,
        phone,
        address,
        working_hours,
        landmark,
        google_maps_url,
        yandex_maps_url,
        latitude,
        longitude
    )

    return RedirectResponse(
        url="/clinic-settings",
        status_code=303
    )


# =========================
# BOT MENYUSI SOZLAMALARI
# =========================

@router.post("/clinic-settings/menu-update")
def update_clinic_menu(
    request: Request,
    enabled_buttons: list[str] = Form(default=[])
):

    clinic_id = request.session.get("clinic_id")

    if clinic_id is None:
        return RedirectResponse(
            url="/clinic-settings",
            status_code=303
        )

    allowed_buttons = [
        "appointments",
        "doctors",
        "diagnostics",
        "laboratory",
        "treatment",
        "operations",
        "patient_results",
        "clinic_info"
    ]

    enabled_buttons = [
        button for button in enabled_buttons
        if button in allowed_buttons
    ]

    button_order = allowed_buttons.copy()

    update_bot_menu_settings(
        clinic_id=clinic_id,
        enabled_buttons=enabled_buttons,
        button_order=button_order
    )

    return RedirectResponse(
        url="/clinic-settings",
        status_code=303
    )


# =========================
# TELEGRAM BOTNI ULASH
# =========================

@router.post("/clinic-settings/connect-bot")
def connect_clinic_bot(
    request: Request,
    bot_token: str = Form(...)
):

    clinic_id = request.session.get("clinic_id")

    if clinic_id is None:
        return RedirectResponse(
            url="/clinic-settings",
            status_code=303
        )

    bot_token = bot_token.strip()

    if not bot_token:
        return RedirectResponse(
            url="/clinic-settings?bot_error=empty",
            status_code=303
        )

    # Telegram tokenini tekshirish
    bot_info = check_telegram_token(bot_token)

    if not bot_info.get("valid"):
        return RedirectResponse(
            url="/clinic-settings?bot_error=invalid",
            status_code=303
        )

    # Token boshqa klinikaga ulanganligini tekshirish
    if is_bot_token_used_by_another_clinic(clinic_id, bot_token):
        return RedirectResponse(
            url="/clinic-settings?bot_error=duplicate",
            status_code=303
        )

    # Tokenni shifrlab saqlash
    save_clinic_bot_token(
        clinic_id=clinic_id,
        token=bot_token,
        bot_username=bot_info.get("username")
    )

    return RedirectResponse(
        url="/clinic-settings?bot_success=connected",
        status_code=303
    )


# =========================
# TELEGRAM BOTNI UZISH
# =========================

@router.post("/clinic-settings/disconnect-bot")
def disconnect_bot(request: Request):

    clinic_id = request.session.get("clinic_id")

    if clinic_id is None:
        return RedirectResponse(
            url="/clinic-settings",
            status_code=303
        )

    disconnect_clinic_bot(clinic_id)

    return RedirectResponse(
        url="/clinic-settings?bot_success=disconnected",
        status_code=303
    )


# =========================
# KLINIKA MENYUSI SOZLAMALARINI OLISH
# =========================

def get_clinic_menu_settings(clinic_id):

    query = """
        SELECT enabled_buttons, button_order
        FROM clinic_bot_settings
        WHERE clinic_id = %s
    """

    result = fetch_one(query, (clinic_id,))

    if not result:
        default_buttons = [
            "doctors",
            "diagnostics",
            "laboratory",
            "treatment",
            "operations",
            "patient_results",
            "clinic_info"
        ]

        return {
            "enabled_buttons": default_buttons,
            "button_order": default_buttons
        }

    return {
        "enabled_buttons": result[0] or [],
        "button_order": result[1] or []
    }


# =========================
# KLINIKA ADMIN AI BOSHQARUVI
# =========================

@router.post("/clinic-settings/ai-update")
def update_clinic_ai(
    request: Request,
    ai_enabled: str = Form(...)
):

    clinic_id = request.session.get("clinic_id")

    if clinic_id is None:
        return RedirectResponse(
            url="/clinic-settings",
            status_code=303
        )

    # Platform Admin ruxsatini tekshirish
    platform_ai_enabled = get_clinic_ai_status(clinic_id)

    # Platform Admin AI'ni o'chirgan bo'lsa,
    # Klinika Admin uni yoqa olmaydi.
    if not platform_ai_enabled:
        return RedirectResponse(
            url="/clinic-settings?ai_error=platform_disabled",
            status_code=303
        )

    clinic_ai_enabled = ai_enabled.lower() == "true"

    update_clinic_admin_ai_status(
        clinic_id,
        clinic_ai_enabled
    )

    return RedirectResponse(
        url="/clinic-settings?ai_success=updated",
        status_code=303
    )
