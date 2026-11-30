from fastapi import APIRouter, Form, HTTPException
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates

from repositories.treatment_repository import (
    get_all_treatment,
    get_treatment_by_id,
    create_treatment,
    update_treatment,
    delete_treatment,
)

router = APIRouter()


# =========================
# AUTH / CLINIC ID
# =========================

def get_user_clinic_id(request: Request):
    role = request.session.get("role")

    if role == "platform_admin":
        return None

    clinic_id = request.session.get("clinic_id")

    if clinic_id is None:
        raise HTTPException(
            status_code=403,
            detail="Klinika ID aniqlanmadi"
        )

    return int(clinic_id)


def is_platform_admin(request: Request):
    return request.session.get("role") == "platform_admin"


# =========================
# TREATMENT - READ
# =========================

@router.get("/treatment")
def treatment_page(request: Request):

    clinic_id = get_user_clinic_id(request)

    columns, rows = get_all_treatment(clinic_id)

    return templates.TemplateResponse(
        request=request,
        name="treatment.html",
        context={
            "columns": columns,
            "rows": rows,
        }
    )


# =========================
# TREATMENT - CREATE PAGE
# =========================

@router.get("/treatment/add")
def treatment_add_page(request: Request):

    get_user_clinic_id(request)

    return templates.TemplateResponse(
        request=request,
        name="treatment_add.html",
        context={}
    )


# =========================
# TREATMENT - CREATE
# =========================

@router.post("/treatment/add")
def treatment_add(
    request: Request,
    clinic_id: int = Form(None),
    name: str = Form(...),
    category: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    duration: str = Form(...),
    preparation: str = Form(...),
):

    # PLATFORM ADMIN
    if is_platform_admin(request):

        if clinic_id is None:
            raise HTTPException(
                status_code=400,
                detail="Clinic ID kiritilishi kerak"
            )

        actual_clinic_id = clinic_id

    # CLINIC ADMIN
    else:

        actual_clinic_id = get_user_clinic_id(request)

    create_treatment(
        clinic_id=actual_clinic_id,
        name=name,
        category=category,
        description=description,
        price=price,
        duration=duration,
        preparation=preparation,
    )

    return RedirectResponse(
        url="/treatment",
        status_code=303
    )


# =========================
# TREATMENT - EDIT PAGE
# =========================

@router.get("/treatment/edit/{treatment_id}")
def treatment_edit_page(
    request: Request,
    treatment_id: int,
):

    clinic_id = get_user_clinic_id(request)

    treatment = get_treatment_by_id(
        treatment_id=treatment_id,
        clinic_id=clinic_id,
    )

    if treatment is None:
        raise HTTPException(
            status_code=404,
            detail="Muolaja topilmadi yoki ruxsat yo'q"
        )

    return templates.TemplateResponse(
        request=request,
        name="treatment_edit.html",
        context={
            "treatment": treatment,
        }
    )


# =========================
# TREATMENT - UPDATE
# =========================

@router.post("/treatment/edit/{treatment_id}")
def treatment_edit(
    request: Request,
    treatment_id: int,

    clinic_id: int = Form(None),

    name: str = Form(...),
    category: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    duration: str = Form(...),
    preparation: str = Form(...),
):

    user_clinic_id = get_user_clinic_id(request)

    # MUOLAJANI AVVAL TEKSHIRAMIZ
    existing_treatment = get_treatment_by_id(
        treatment_id=treatment_id,
        clinic_id=user_clinic_id,
    )

    if existing_treatment is None:
        raise HTTPException(
            status_code=404,
            detail="Muolaja topilmadi yoki ruxsat yo'q"
        )

    # PLATFORM ADMIN
    if is_platform_admin(request):

        actual_clinic_id = None

    # CLINIC ADMIN
    else:

        actual_clinic_id = user_clinic_id

    update_treatment(
        treatment_id=treatment_id,
        clinic_id=actual_clinic_id,
        name=name,
        category=category,
        description=description,
        price=price,
        duration=duration,
        preparation=preparation,
    )

    return RedirectResponse(
        url="/treatment",
        status_code=303
    )


# =========================
# TREATMENT - DELETE
# =========================

@router.post("/treatment/delete/{treatment_id}")
def treatment_delete(
    request: Request,
    treatment_id: int,
):

    clinic_id = get_user_clinic_id(request)

    # O'CHIRISHDAN OLDIN TEKSHIRISH
    treatment = get_treatment_by_id(
        treatment_id=treatment_id,
        clinic_id=clinic_id,
    )

    if treatment is None:
        raise HTTPException(
            status_code=404,
            detail="Muolaja topilmadi yoki ruxsat yo'q"
        )

    delete_treatment(
        treatment_id=treatment_id,
        clinic_id=clinic_id,
    )

    return RedirectResponse(
        url="/treatment",
        status_code=303
    )