"""Klinikalar bo'yicha yoqilgan funksiyalar."""

# Qabulga yozilish hozircha faqat shu klinikalarda ko'rinadi.
# Admin panelda qabullar sahifasi tayyor bo'lgach, bu sozlama bazaga o'tadi.
APPOINTMENT_CLINIC_IDS = {1}


def appointments_enabled(clinic_id):
    return clinic_id in APPOINTMENT_CLINIC_IDS
