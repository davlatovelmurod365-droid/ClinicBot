from fastapi import APIRouter, Form, HTTPException
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates
from routers.common import get_clinics_for_select, resolve_clinic_id

from repositories.specialty_repository import (
    get_all_specialties,
    get_specialty_by_id,
    create_specialty,
    update_specialty,
    delete_specialty,
)

router = APIRouter()


def get_user_clinic_id(request: Request):
    role = request.session.get("role")
    clinic_id = request.session.get("clinic_id")

    if role == "platform_admin":
        return None

    if role == "clinic_admin" or role == "staff":
        if clinic_id is None:
            raise HTTPException(status_code=403, detail="Klinika aniqlanmadi")
        return clinic_id

    raise HTTPException(status_code=403, detail="Ruxsat yo'q")


# =========================
# SPECIALTIES - READ
# =========================

@router.get("/specialties")
def specialties(request: Request):
    clinic_id = get_user_clinic_id(request)

    columns, rows = get_all_specialties(clinic_id)

    return templates.TemplateResponse(
        request=request,
        name="specialties.html",
        context={
            "columns": columns,
            "rows": rows
        }
    )


# =========================
# SPECIALTIES - CREATE
# =========================

@router.get("/specialties/add")
def add_specialty_page(request: Request):
    clinic_id = get_user_clinic_id(request)

    return templates.TemplateResponse(
        request=request,
        name="specialty_add.html",
        context={"clinics": get_clinics_for_select(clinic_id)}
    )


@router.post("/specialties/add")
def add_specialty(
    request: Request,
    name: str = Form(...),
    clinic_id: int | None = Form(None),
):
    clinic_id = resolve_clinic_id(get_user_clinic_id(request), clinic_id)

    create_specialty(
        clinic_id=clinic_id,
        name=name,
    )

    return RedirectResponse(
        url="/specialties",
        status_code=303
    )


# =========================
# SPECIALTIES - UPDATE
# =========================

@router.get("/specialties/{specialty_id}/edit")
def edit_specialty_page(request: Request, specialty_id: int):
    clinic_id = get_user_clinic_id(request)

    specialty = get_specialty_by_id(
        specialty_id,
        clinic_id
    )

    if specialty is None:
        raise HTTPException(
            status_code=404,
            detail="Mutaxassislik topilmadi yoki ruxsat yo'q"
        )

    return templates.TemplateResponse(
        request=request,
        name="specialty_edit.html",
        context={"specialty": specialty}
    )


@router.post("/specialties/{specialty_id}/edit")
def edit_specialty(
    request: Request,
    specialty_id: int,
    name: str = Form(...),
):
    clinic_id = get_user_clinic_id(request)

    specialty = get_specialty_by_id(
        specialty_id,
        clinic_id
    )

    if specialty is None:
        raise HTTPException(
            status_code=404,
            detail="Mutaxassislik topilmadi yoki ruxsat yo'q"
        )

    update_specialty(
        specialty_id=specialty_id,
        clinic_id=clinic_id,
        name=name,
    )

    return RedirectResponse(
        url="/specialties",
        status_code=303
    )


# =========================
# SPECIALTIES - DELETE
# =========================

@router.post("/specialties/{specialty_id}/delete")
def delete_specialty_route(
    request: Request,
    specialty_id: int
):
    clinic_id = get_user_clinic_id(request)

    specialty = get_specialty_by_id(
        specialty_id,
        clinic_id
    )

    if specialty is None:
        raise HTTPException(
            status_code=404,
            detail="Mutaxassislik topilmadi yoki ruxsat yo'q"
        )

    delete_specialty(
        specialty_id,
        clinic_id
    )

    return RedirectResponse(
        url="/specialties",
        status_code=303
    )