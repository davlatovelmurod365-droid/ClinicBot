
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

from repositories.clinic_settings_repository import (
    get_clinic_menu_settings,
    get_clinic_ai_status,
    get_clinic_admin_ai_status,
)


# =========================
# BO'LIMLAR
# =========================

BUTTONS = {
    "doctors": "👨‍⚕️ Shifokorlar",
    "diagnostics": "🔬 Diagnostika",
    "laboratory": "🧪 Laboratoriya",
    "treatment": "💊 Davolash",
    "operations": "🏥 Operatsiyalar",
    "patient_results": "📄 Natijalarim",
    "clinic_info": "📍 Klinika haqida",
}

AI_BUTTON = "🤖 AI yordamchi"


# =========================
# KLINIKA UCHUN DINAMIK MENYU
# =========================

def get_main_menu(clinic_id):

    settings = get_clinic_menu_settings(clinic_id)

    enabled_buttons = settings["enabled_buttons"]
    button_order = settings["button_order"]

    keyboard = []
    row = []

    for button_key in button_order:

        if button_key not in enabled_buttons:
            continue

        button_text = BUTTONS.get(button_key)

        if not button_text:
            continue

        row.append(KeyboardButton(text=button_text))

        if len(row) == 2:
            keyboard.append(row)
            row = []

    # AI ikkala ruxsat ham yoqilgan bo'lsa ko'rinadi
    platform_ai_enabled = get_clinic_ai_status(clinic_id)
    clinic_ai_enabled = get_clinic_admin_ai_status(clinic_id)

    print("========== AI MENU TEST ==========")
    print("CLINIC ID:", clinic_id)
    print("PLATFORM AI:", platform_ai_enabled)
    print("CLINIC AI:", clinic_ai_enabled)
    print("AI BUTTON:", platform_ai_enabled and clinic_ai_enabled)
    print("==================================")
    if platform_ai_enabled and clinic_ai_enabled:
        row.append(KeyboardButton(text=AI_BUTTON))

    if row:
        keyboard.append(row)

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Bo‘limni tanlang..."
    )
