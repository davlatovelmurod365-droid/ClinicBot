
from fastapi import APIRouter, Form, HTTPException, status
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates

from repositories.patients_repository import (
    get_all_patients,
    get_patient_by_id,
    create_patient,
    update_patient,
    delete_patient,
)

from repositories.clinic_repository import (
    get_all_clinics,
    get_clinic_by_id,
)


router = APIRouter()


# =========================
# SESSION / ROLE
# =========================

def is_platform_admin(request: Request):
    return request.session.get("role") == "platform_admin"


def get_user_clinic_id(request: Request):
    role = request.session.get("role")

    if role == "platform_admin":
        return None

    if role != "clinic_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu bo'limga kirishga ruxsat yo'q."
        )

    clinic_id = request.session.get("clinic_id")

    try:
        clinic_id = int(clinic_id)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Klinika ma'lumotlari noto'g'ri."
        )

    if clinic_id <= 0 or get_clinic_by_id(clinic_id) is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sizga biriktirilgan klinika mavjud emas."
        )

    return clinic_id


def validate_selected_clinic(clinic_id):
    try:
        clinic_id = int(clinic_id)
    except (ValueError, TypeError):
        raise ValueError("Klinikani tanlash shart!")

    if clinic_id <= 0 or get_clinic_by_id(clinic_id) is None:
        raise ValueError("Tanlangan klinika mavjud emas!")

    return clinic_id


def get_clinics_for_platform_admin(request: Request):
    if not is_platform_admin(request):
        return []

    _, clinics = get_all_clinics()
    return clinics


# =========================
# PATIENTS - READ
# =========================

@router.get("/patients")
def patients_page(
    request: Request,
    q: str = "",
    clinic_filter: str = ""
):
    user_clinic_id = get_user_clinic_id(request)
    platform_admin = is_platform_admin(request)

    # Platform Admin klinika filtrini tanlashi mumkin
    if platform_admin:
        # "Barcha klinikalar" tanlansa, brauzer bo'sh qiymat yuboradi.
        try:
            selected_filter = (
                validate_selected_clinic(clinic_filter)
                if clinic_filter else None
            )
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error))
    else:
        # Clinic Admin yuborgan filtrga ishonmaymiz
        selected_filter = None

    columns, rows = get_all_patients(
        clinic_id=user_clinic_id,
        search=q,
        clinic_filter=selected_filter
    )

    clinics = get_clinics_for_platform_admin(request)

    return templates.TemplateResponse(
        request=request,
        name="patients.html",
        context={
            "columns": columns,
            "rows": rows,
            "q": q,
            "clinics": clinics,
            "clinic_filter": selected_filter,
            "is_platform_admin": platform_admin,
        }
    )


# =========================
# PATIENTS - CREATE PAGE
# =========================

@router.get("/patients/add")
def patients_add_page(request: Request):
    clinic_id = get_user_clinic_id(request)

    clinics = get_clinics_for_platform_admin(request)

    return templates.TemplateResponse(
        request=request,
        name="patients_add.html",
        context={
            "clinics": clinics,
            "clinic_id": clinic_id,
            "is_platform_admin": is_platform_admin(request),
        }
    )


# =========================
# PATIENTS - CREATE
# =========================

@router.post("/patients/add")
def patients_add(
    request: Request,
    full_name: str = Form(...),
    phone: str = Form(None),
    telegram_id: int = Form(None),
    birth_date: str = Form(None),
    clinic_id: int = Form(None),
):
    if not full_name.strip():
        raise HTTPException(
            status_code=400,
            detail="Bemorning ism-familiyasi majburiy."
        )

    if is_platform_admin(request):
        try:
            selected_clinic_id = validate_selected_clinic(clinic_id)
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            )
    else:
        selected_clinic_id = get_user_clinic_id(request)

    create_patient(
        clinic_id=selected_clinic_id,
        full_name=full_name.strip(),
        phone=phone.strip() if phone else None,
        telegram_id=telegram_id,
        birth_date=birth_date or None,
    )

    return RedirectResponse(
        url="/patients",
        status_code=303
    )


# =========================
# PATIENTS - EDIT PAGE
# =========================

@router.get("/patients/edit/{patient_id}")
def patients_edit_page(
    request: Request,
    patient_id: int
):
    clinic_id = get_user_clinic_id(request)

    patient = get_patient_by_id(
        patient_id,
        clinic_id
    )

    if not patient:
        return RedirectResponse(
            url="/patients",
            status_code=303
        )

    clinics = get_clinics_for_platform_admin(request)

    return templates.TemplateResponse(
        request=request,
        name="patients_edit.html",
        context={
            "patient": patient,
            "clinics": clinics,
            "clinic_id": clinic_id,
            "is_platform_admin": is_platform_admin(request),
        }
    )


# =========================
# PATIENTS - UPDATE
# =========================

@router.post("/patients/edit/{patient_id}")
def patients_edit(
    request: Request,
    patient_id: int,
    full_name: str = Form(...),
    phone: str = Form(None),
    telegram_id: int = Form(None),
    birth_date: str = Form(None),
    clinic_id: int = Form(None),
):
    if not full_name.strip():
        raise HTTPException(
            status_code=400,
            detail="Bemorning ism-familiyasi majburiy."
        )

    user_clinic_id = get_user_clinic_id(request)

    patient = get_patient_by_id(
        patient_id,
        user_clinic_id
    )

    if not patient:
        return RedirectResponse(
            url="/patients",
            status_code=303
        )

    if is_platform_admin(request):
        try:
            selected_clinic_id = validate_selected_clinic(clinic_id)
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        scope_clinic_id = None

    else:
        selected_clinic_id = user_clinic_id
        scope_clinic_id = user_clinic_id

    try:
        update_patient(
            patient_id=patient_id,
            clinic_id=selected_clinic_id,
            full_name=full_name.strip(),
            phone=phone.strip() if phone else None,
            telegram_id=telegram_id,
            birth_date=birth_date or None,
            scope_clinic_id=scope_clinic_id,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))

    return RedirectResponse(
        url="/patients",
        status_code=303
    )


# =========================
# PATIENTS - DELETE
# =========================

@router.post("/patients/delete/{patient_id}")
def patients_delete(
    request: Request,
    patient_id: int
):
    clinic_id = get_user_clinic_id(request)

    try:
        delete_patient(
            patient_id,
            clinic_id
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))

    return RedirectResponse(
        url="/patients",
        status_code=303
    )
