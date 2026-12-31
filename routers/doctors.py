from fastapi import APIRouter, Form, HTTPException
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates
from services.schedule import schedule_error
from routers.common import get_clinics_for_select, resolve_clinic_id

from repositories.doctor_repository import (
    get_all_doctors,
    get_doctor_by_id,
    create_doctor,
    update_doctor,
    delete_doctor,
)

router = APIRouter()


# =========================
# ACCESS CONTROL
# =========================

def get_user_clinic_id(request: Request):
    role = request.session.get("role")

    if role == "platform_admin":
        return None

    if role in ("clinic_admin", "staff"):
        clinic_id = request.session.get("clinic_id")

        if clinic_id is not None:
            return clinic_id

    raise HTTPException(
        status_code=403,
        detail="Ruxsat yo'q"
    )


def check_schedule(working_days, working_hours):
    """Noto'g'ri jadval saqlansa, bemorlar bu shifokorga yozila olmaydi."""
    error = schedule_error(working_days, working_hours)

    if error:
        raise HTTPException(status_code=400, detail=error)


# =========================
# DOCTORS - READ
# =========================

@router.get("/doctors")
def doctors(request: Request):
    clinic_id = get_user_clinic_id(request)

    columns, rows = get_all_doctors(
        clinic_id=clinic_id
    )

    return templates.TemplateResponse(
        request=request,
        name="doctors.html",
        context={
            "columns": columns,
            "rows": rows
        }
    )


# =========================
# DOCTORS - CREATE
# =========================

@router.get("/doctors/add")
def add_doctor_page(request: Request):
    clinic_id = get_user_clinic_id(request)

    return templates.TemplateResponse(
        request=request,
        name="doctor_add.html",
        context={"clinics": get_clinics_for_select(clinic_id)}
    )


@router.post("/doctors/add")
def add_doctor(
    request: Request,
    full_name: str = Form(...),
    specialty: str = Form(...),
    experience: int = Form(...),
    phone: str = Form(...),
    working_days: str = Form(...),
    working_hours: str = Form(...),
    consultation_price: float = Form(...),
    clinic_id: int | None = Form(None),
):
    clinic_id = resolve_clinic_id(get_user_clinic_id(request), clinic_id)
    check_schedule(working_days, working_hours)

    create_doctor(
        clinic_id=clinic_id,
        full_name=full_name,
        specialty=specialty,
        experience=experience,
        phone=phone,
        working_days=working_days,
        working_hours=working_hours,
        consultation_price=consultation_price,
    )

    return RedirectResponse(
        url="/doctors",
        status_code=303
    )


# =========================
# DOCTORS - UPDATE
# =========================

@router.get("/doctors/{doctor_id}/edit")
def edit_doctor_page(
    request: Request,
    doctor_id: int
):
    clinic_id = get_user_clinic_id(request)

    doctor = get_doctor_by_id(
        doctor_id=doctor_id,
        clinic_id=clinic_id
    )

    if doctor is None:
        raise HTTPException(
            status_code=404,
            detail="Shifokor topilmadi yoki sizda ruxsat yo'q"
        )

    return templates.TemplateResponse(
        request=request,
        name="doctor_edit.html",
        context={
            "doctor": doctor
        }
    )


@router.post("/doctors/{doctor_id}/edit")
def edit_doctor(
    request: Request,
    doctor_id: int,
    full_name: str = Form(...),
    specialty: str = Form(...),
    experience: int = Form(...),
    phone: str = Form(...),
    working_days: str = Form(...),
    working_hours: str = Form(...),
    consultation_price: float = Form(...),
):
    clinic_id = get_user_clinic_id(request)

    doctor = get_doctor_by_id(
        doctor_id=doctor_id,
        clinic_id=clinic_id
    )

    if doctor is None:
        raise HTTPException(
            status_code=404,
            detail="Shifokor topilmadi yoki sizda ruxsat yo'q"
        )

    check_schedule(working_days, working_hours)

    update_doctor(
        doctor_id=doctor_id,
        full_name=full_name,
        specialty=specialty,
        experience=experience,
        phone=phone,
        working_days=working_days,
        working_hours=working_hours,
        consultation_price=consultation_price,
        clinic_id=clinic_id
    )

    return RedirectResponse(
        url="/doctors",
        status_code=303
    )


# =========================
# DOCTORS - DELETE
# =========================

@router.post("/doctors/{doctor_id}/delete")
def delete_doctor_route(
    request: Request,
    doctor_id: int
):
    clinic_id = get_user_clinic_id(request)

    doctor = get_doctor_by_id(
        doctor_id=doctor_id,
        clinic_id=clinic_id
    )

    if doctor is None:
        raise HTTPException(
            status_code=404,
            detail="Shifokor topilmadi yoki sizda ruxsat yo'q"
        )

    delete_doctor(
        doctor_id=doctor_id,
        clinic_id=clinic_id
    )

    return RedirectResponse(
        url="/doctors",
        status_code=303
    )