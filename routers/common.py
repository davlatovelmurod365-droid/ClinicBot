"""Routerlar uchun umumiy yordamchi funksiyalar."""
from fastapi import HTTPException

from repositories.clinic_repository import get_all_clinics, get_clinic_by_id


def get_clinics_for_select(user_clinic_id):
    """Klinika tanlash ro'yxati faqat Platform Admin uchun kerak."""
    if user_clinic_id is not None:
        return []

    _, clinics = get_all_clinics()
    return clinics


def resolve_clinic_id(user_clinic_id, form_clinic_id):
    """
    Yangi yozuv qaysi klinikaga tegishli ekanini aniqlaydi.

    Clinic Admin: har doim o'z klinikasi, formadagi qiymatga ishonilmaydi.
    Platform Admin: formada klinikani tanlashi shart.
    """
    if user_clinic_id is not None:
        return user_clinic_id

    if form_clinic_id is None or get_clinic_by_id(form_clinic_id) is None:
        raise HTTPException(status_code=400, detail="Klinikani tanlang.")

    return form_clinic_id
