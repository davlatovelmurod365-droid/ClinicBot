
from repositories.patient_preferences_repository import (
    get_patient_language,
    save_patient_language,
)


# =====================================
# TILLAR
# =====================================

DEFAULT_LANGUAGE = "uz"

SUPPORTED_LANGUAGES = (
    "uz",
    "uz_cyrl",
    "ru",
)


# =====================================
# FOYDALANUVCHI TILINI OLISH
# =====================================

def get_language(clinic_id, telegram_id):

    if clinic_id is None or telegram_id is None:
        return DEFAULT_LANGUAGE

    language = get_patient_language(
        clinic_id,
        telegram_id
    )

    if language not in SUPPORTED_LANGUAGES:
        return DEFAULT_LANGUAGE

    return language


# =====================================
# FOYDALANUVCHI TILINI O'ZGARTIRISH
# =====================================

def set_language(clinic_id, telegram_id, language):

    if clinic_id is None:
        raise ValueError("Klinika ID aniqlanmadi!")

    if telegram_id is None:
        raise ValueError("Telegram ID aniqlanmadi!")

    if language not in SUPPORTED_LANGUAGES:
        raise ValueError("Tanlangan til qo'llab-quvvatlanmaydi!")

    return save_patient_language(
        clinic_id,
        telegram_id,
        language
    )
