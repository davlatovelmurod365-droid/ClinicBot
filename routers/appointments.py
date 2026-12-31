from datetime import datetime
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import RedirectResponse
from starlette.requests import Request

from repositories.appointment_repository import (
    STATUS_LABELS,
    STATUS_TRANSITIONS,
    change_appointment_status,
    get_appointments,
)
from routers.common import get_clinics_for_select
from web_templates import templates


router = APIRouter()

TIMEZONE = ZoneInfo("Asia/Tashkent")

PERIODS = {
    "upcoming": "Bugun va keyingi kunlar",
    "today": "Faqat bugun",
    "past": "O'tgan kunlar",
    "all": "Barcha sanalar",
}


def get_user_clinic_id(request: Request):
    """Platform Admin uchun None, Clinic Admin uchun o'z klinikasi."""
    role = request.session.get("role")

    if role == "platform_admin":
        return None

    clinic_id = request.session.get("clinic_id")

    if role != "clinic_admin" or clinic_id is None:
        raise HTTPException(status_code=403, detail="Ruxsat yo'q")

    return clinic_id


# =========================
# QABULLAR RO'YXATI
# =========================

@router.get("/appointments")
def appointments_page(
    request: Request,
    period: str = "upcoming",
    status: str = "",
    clinic_filter: str = "",
):
    user_clinic_id = get_user_clinic_id(request)
    clinics = get_clinics_for_select(user_clinic_id)

    # Noto'g'ri filtr qiymatlari e'tiborga olinmaydi.
    if period not in PERIODS:
        period = "upcoming"

    if status not in STATUS_LABELS:
        status = ""

    # Clinic Admin yuborgan klinika filtriga ishonmaymiz (clinics bo'sh).
    if clinic_filter not in {str(clinic[0]) for clinic in clinics}:
        clinic_filter = ""

    today = datetime.now(TIMEZONE).date()
    appointments = get_appointments(
        clinic_id=(
            user_clinic_id if user_clinic_id is not None
            else int(clinic_filter) if clinic_filter else None
        ),
        status=status or None,
        date_from=today if period in ("upcoming", "today") else None,
        date_to=today if period in ("today", "past") else None,
    )

    if period == "past":
        appointments = [a for a in appointments if a["date"] < today]

    return templates.TemplateResponse(
        request=request,
        name="appointments.html",
        context={
            "title": "Qabullar",
            "appointments": appointments,
            "clinics": clinics,
            "periods": PERIODS,
            "status_labels": STATUS_LABELS,
            "transitions": STATUS_TRANSITIONS,
            "filters": {
                "period": period,
                "status": status,
                "clinic_filter": clinic_filter,
            },
        }
    )


# =========================
# QABUL HOLATINI O'ZGARTIRISH
# =========================

@router.post("/appointments/{appointment_id}/status")
def appointment_status(
    request: Request,
    appointment_id: int,
    new_status: str = Form(...),
    period: str = Form("upcoming"),
    status: str = Form(""),
    clinic_filter: str = Form(""),
):
    clinic_id = get_user_clinic_id(request)

    if not change_appointment_status(appointment_id, new_status, clinic_id):
        raise HTTPException(
            status_code=409,
            detail="Qabul topilmadi yoki uning holati allaqachon o'zgargan. "
                   "Ro'yxatni yangilab ko'ring."
        )

    # Admin o'sha filtrlangan ro'yxatga qaytadi.
    filters = urlencode({
        "period": period, "status": status, "clinic_filter": clinic_filter
    })

    return RedirectResponse(url=f"/appointments?{filters}", status_code=303)
