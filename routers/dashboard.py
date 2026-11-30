
from fastapi import APIRouter, HTTPException, status
from starlette.requests import Request

from web_templates import templates

from repositories.clinic_repository import (
    get_all_clinics,
    get_clinic_by_id,
)
from repositories.specialty_repository import get_all_specialties
from repositories.doctor_repository import get_all_doctors


router = APIRouter()


@router.get("/")
def home(request: Request):

    # Session ma'lumotlari
    role = request.session.get("role")
    clinic_id = request.session.get("clinic_id")

    # =========================
    # PLATFORM ADMIN
    # =========================

    if role == "platform_admin":

        _, clinics = get_all_clinics()
        _, specialties = get_all_specialties()
        _, doctors = get_all_doctors()

        clinics_count = len(clinics)
        specialties_count = len(specialties)
        doctors_count = len(doctors)

    # =========================
    # CLINIC ADMIN
    # =========================

    elif role == "clinic_admin":

        try:
            clinic_id = int(clinic_id)
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Klinika ma'lumotlari topilmadi."
            )

        if clinic_id <= 0:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Klinika ID noto'g'ri."
            )

        # Faqat o'z klinikasini tekshirish
        clinic = get_clinic_by_id(clinic_id)

        if clinic is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Sizga biriktirilgan klinika mavjud emas."
            )

        # Faqat o'z klinikasining ma'lumotlari
        _, specialties = get_all_specialties(clinic_id)
        _, doctors = get_all_doctors(clinic_id)

        clinics_count = 1
        specialties_count = len(specialties)
        doctors_count = len(doctors)

    # =========================
    # NOTO'G'RI ROLE
    # =========================

    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Dashboardga kirishga ruxsat yo'q."
        )

    # =========================
    # DASHBOARD
    # =========================

    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "clinics_count": clinics_count,
            "specialties_count": specialties_count,
            "doctors_count": doctors_count,
        }
    )
