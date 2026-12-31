
from fastapi import APIRouter, Form, HTTPException, status
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates

from repositories.patient_results_repository import (
    get_all_patient_results,
    get_patient_result_by_id,
    create_patient_result,
    update_patient_result,
    delete_patient_result,
)

from repositories.patients_repository import get_all_patients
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
            detail="Klinika ID noto'g'ri."
        )

    if clinic_id <= 0 or get_clinic_by_id(clinic_id) is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sizga biriktirilgan klinika mavjud emas."
        )

    return clinic_id


# =========================
# CLINIC VALIDATION
# =========================

def validate_clinic_id(clinic_id):
    try:
        clinic_id = int(clinic_id)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Klinikani tanlash shart."
        )

    if clinic_id <= 0 or get_clinic_by_id(clinic_id) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tanlangan klinika mavjud emas."
        )

    return clinic_id


def get_clinics_for_platform_admin(request: Request):
    if not is_platform_admin(request):
        return []

    _, clinics = get_all_clinics()
    return clinics


# =========================
# RESULTS - READ
# =========================

@router.get("/patient-results")
def patient_results_page(request: Request):

    clinic_id = get_user_clinic_id(request)

    columns, rows = get_all_patient_results(clinic_id)

    return templates.TemplateResponse(
        request=request,
        name="patient_results.html",
        context={
            "columns": columns,
            "rows": rows,
        }
    )


# =========================
# RESULTS - CREATE PAGE
# =========================

@router.get("/patient-results/add")
def patient_results_add_page(request: Request):

    clinic_id = get_user_clinic_id(request)

    patient_columns, patients = get_all_patients(
        clinic_id=clinic_id
    )

    clinics = get_clinics_for_platform_admin(request)

    return templates.TemplateResponse(
        request=request,
        name="patient_results_add.html",
        context={
            "patients": patients,
            "clinics": clinics,
            "clinic_id": clinic_id,
            "is_platform_admin": is_platform_admin(request),
        }
    )


# =========================
# RESULTS - CREATE
# =========================

@router.post("/patient-results/add")
def patient_results_add(
    request: Request,
    patient_id: int = Form(...),
    test_name: str = Form(...),
    result_text: str = Form(...),
    result_date: str = Form(None),
    doctor_name: str = Form(None),
    clinic_id: int = Form(None),
):

    if is_platform_admin(request):
        selected_clinic_id = validate_clinic_id(clinic_id)
    else:
        selected_clinic_id = get_user_clinic_id(request)

    try:
        create_patient_result(
            clinic_id=selected_clinic_id,
            patient_id=patient_id,
            test_name=test_name,
            result_text=result_text,
            result_date=result_date or None,
            doctor_name=doctor_name or None,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return RedirectResponse(
        url="/patient-results",
        status_code=303
    )


# =========================
# RESULTS - EDIT PAGE
# =========================

@router.get("/patient-results/edit/{result_id}")
def patient_results_edit_page(
    request: Request,
    result_id: int
):

    clinic_id = get_user_clinic_id(request)

    result = get_patient_result_by_id(
        result_id,
        clinic_id
    )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Natija topilmadi yoki ruxsat yo'q."
        )

    patient_columns, patients = get_all_patients(
        clinic_id=clinic_id
    )

    clinics = get_clinics_for_platform_admin(request)

    return templates.TemplateResponse(
        request=request,
        name="patient_results_edit.html",
        context={
            "result": result,
            "patients": patients,
            "clinics": clinics,
            "clinic_id": clinic_id,
            "is_platform_admin": is_platform_admin(request),
        }
    )


# =========================
# RESULTS - UPDATE
# =========================

@router.post("/patient-results/edit/{result_id}")
def patient_results_edit(
    request: Request,
    result_id: int,
    patient_id: int = Form(...),
    test_name: str = Form(...),
    result_text: str = Form(...),
    result_date: str = Form(None),
    doctor_name: str = Form(None),
    clinic_id: int = Form(None),
):

    user_clinic_id = get_user_clinic_id(request)

    # Natija mavjudligini va klinikaga tegishliligini tekshirish
    existing_result = get_patient_result_by_id(
        result_id,
        user_clinic_id
    )

    if not existing_result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Natija topilmadi yoki ruxsat yo'q."
        )

    # Platform Admin
    if is_platform_admin(request):
        selected_clinic_id = validate_clinic_id(clinic_id)
        scope_clinic_id = None

    # Clinic Admin
    else:
        selected_clinic_id = user_clinic_id
        scope_clinic_id = user_clinic_id

    try:
        update_patient_result(
            result_id=result_id,
            clinic_id=selected_clinic_id,
            patient_id=patient_id,
            test_name=test_name,
            result_text=result_text,
            result_date=result_date or None,
            doctor_name=doctor_name or None,
            scope_clinic_id=scope_clinic_id,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return RedirectResponse(
        url="/patient-results",
        status_code=303
    )


# =========================
# RESULTS - DELETE
# =========================

@router.post("/patient-results/delete/{result_id}")
def patient_results_delete(
    request: Request,
    result_id: int
):

    clinic_id = get_user_clinic_id(request)

    # O'chirishdan oldin natijani tekshirish
    existing_result = get_patient_result_by_id(
        result_id,
        clinic_id
    )

    if not existing_result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Natija topilmadi yoki ruxsat yo'q."
        )

    delete_patient_result(
        result_id,
        clinic_id
    )

    return RedirectResponse(
        url="/patient-results",
        status_code=303
    )
