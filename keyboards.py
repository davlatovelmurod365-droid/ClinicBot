
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

from repositories.clinic_settings_repository import (
    get_clinic_menu_settings,
    get_clinic_ai_status,
    get_clinic_admin_ai_status,
)

from locales import uz, uz_cyrl, ru
from services.features import appointments_enabled

# AI yordamchi tugmasi (eski handlerlar bilan moslik uchun)
AI_BUTTON = "🤖 AI yordamchi"

# =====================================
# TILLAR
# =====================================

# Keyinchalik boshqa klinikalar uchun qayta foydalanish mumkin.
LOCALES = {
    "uz": uz,
    "uz_cyrl": uz_cyrl,
    "ru": ru,
}


# =====================================
# KLINIKA UCHUN DINAMIK MENYU
# HOZIRCHA FAQAT O'ZBEK LOTIN
# =====================================

def get_main_menu(clinic_id, language="uz"):

    # Hozircha barcha klinikalar uchun o'zbek lotin.
    # language parametri eski handlerlar bilan moslik uchun saqlanmoqda.
    locale = uz
    texts = locale.TEXTS

    settings = get_clinic_menu_settings(clinic_id)

    enabled_buttons = settings["enabled_buttons"]
    button_order = settings["button_order"]

    # Tugmalar ichki kalitlari o'zgarmaydi.
    buttons = {
        "doctors": texts["doctors"],
        "diagnostics": texts["diagnostics"],
        "laboratory": texts["laboratory"],
        "treatment": texts["treatment"],
        "operations": texts["operations"],
        "patient_results": texts["patient_results"],
        "clinic_info": texts["clinic_info"],
    }

    keyboard = []
    row = []

    for button_key in button_order:

        if button_key not in enabled_buttons:
            continue

        button_text = buttons.get(button_key)

        if not button_text:
            continue

        row.append(KeyboardButton(text=button_text))

        if len(row) == 2:
            keyboard.append(row)
            row = []
    # Qabulga yozilish — faqat shu funksiya yoqilgan klinikalar uchun.
    if appointments_enabled(clinic_id):
        if row:
            keyboard.append(row)
            row = []

        keyboard.append([
            KeyboardButton(text="📅 Qabulga yozilish"),
            KeyboardButton(text="📋 Mening qabullarim")
        ])
    # AI ikkala ruxsat ham yoqilgan bo'lsa ko'rinadi.
    platform_ai_enabled = get_clinic_ai_status(clinic_id)
    clinic_ai_enabled = get_clinic_admin_ai_status(clinic_id)

    if platform_ai_enabled and clinic_ai_enabled:
        row.append(
            KeyboardButton(text=texts["ai_assistant"])
        )

    if row:
        keyboard.append(row)

    # Tilni o'zgartirish tugmasi vaqtincha yashirildi.

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder=texts["menu_placeholder"]
    )
