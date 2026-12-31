"""Klinikalar bo'yicha yoqilgan funksiyalar."""
from repositories.clinic_settings_repository import get_clinic_menu_settings

# Klinika admini bot menyusini hali yangi sahifada saqlamagan bo'lsa,
# qabulga yozilish avvalgidek faqat shu klinikalarda yoqiq bo'ladi.
DEFAULT_APPOINTMENT_CLINIC_IDS = {1}

# Demo to'lov tugmasi haqiqiy bemorlarni chalg'itmasligi uchun
# faqat namoyish klinikasida ko'rinadi.
DEMO_PAYMENT_CLINIC_IDS = {1}


def appointments_enabled(clinic_id, settings=None):
    """
    Qabulga yozilish shu klinikada yoqilganmi?

    "appointments" kaliti button_order ichida bo'lsa, klinika admini
    sozlamani o'zi saqlagan va uning tanlovi (enabled_buttons) ishlatiladi.
    """
    if clinic_id is None:
        return False

    settings = settings or get_clinic_menu_settings(clinic_id)

    if "appointments" in settings["button_order"]:
        return "appointments" in settings["enabled_buttons"]

    return clinic_id in DEFAULT_APPOINTMENT_CLINIC_IDS


def demo_payment_enabled(clinic_id):
    return clinic_id in DEMO_PAYMENT_CLINIC_IDS
