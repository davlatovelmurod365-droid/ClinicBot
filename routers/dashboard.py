from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, status
from starlette.requests import Request

from web_templates import templates

from repositories.appointment_repository import STATUS_LABELS, get_appointments
from repositories.clinic_repository import get_clinic_by_id
from repositories.dashboard_repository import get_dashboard_stats


router = APIRouter()

WEEKDAYS = ("dushanba", "seshanba", "chorshanba", "payshanba",
            "juma", "shanba", "yakshanba")
MONTHS = ("yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul",
          "avgust", "sentabr", "oktabr", "noyabr", "dekabr")


@router.get("/")
def home(request: Request):

    # Session ma'lumotlari
    role = request.session.get("role")
    clinic_id = request.session.get("clinic_id")

    # =========================
    # PLATFORM ADMIN
    # =========================

    if role == "platform_admin":

        clinic_id = None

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

    today = datetime.now(ZoneInfo("Asia/Tashkent")).date()

    # Bekor qilingan qabullar bugungi navbatda ko'rsatilmaydi.
    appointments = [
        item for item in get_appointments(
            clinic_id=clinic_id, date_from=today, date_to=today
        )
        if item["status"] != "cancelled"
    ]

    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "is_platform": clinic_id is None,
            "stats": get_dashboard_stats(today, clinic_id),
            "appointments": appointments,
            "status_labels": STATUS_LABELS,
            "today_label": (
                f"{today.day}-{MONTHS[today.month - 1]}, "
                f"{WEEKDAYS[today.weekday()]}"
            ),
        }
    )
