from fastapi import APIRouter, Form, HTTPException
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates
from routers.common import get_clinics_for_select, resolve_clinic_id

from repositories.diagnostics_repository import (
    get_all_diagnostics,
    get_diagnostic_by_id,
    create_diagnostic,
    update_diagnostic,
    delete_diagnostic,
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


# =========================
# DIAGNOSTICS - READ
# =========================

@router.get("/diagnostics")
def diagnostics_page(request: Request):
    clinic_id = get_user_clinic_id(request)

    columns, rows = get_all_diagnostics(
        clinic_id=clinic_id
    )

    return templates.TemplateResponse(
        request=request,
        name="diagnostics.html",
        context={
            "columns": columns,
            "rows": rows,
        }
    )


# =========================
# DIAGNOSTICS - CREATE
# =========================

@router.get("/diagnostics/add")
def diagnostic_add_page(request: Request):
    clinic_id = get_user_clinic_id(request)

    return templates.TemplateResponse(
        request=request,
        name="diagnostic_add.html",
        context={"clinics": get_clinics_for_select(clinic_id)}
    )


@router.post("/diagnostics/add")
def diagnostic_add(
    request: Request,
    name: str = Form(...),
    category: str = Form(""),
    description: str = Form(""),
    price: float = Form(0),
    preparation: str = Form(""),
    clinic_id: int | None = Form(None),
):
    clinic_id = resolve_clinic_id(get_user_clinic_id(request), clinic_id)

    create_diagnostic(
        clinic_id=clinic_id,
        name=name,
        category=category,
        description=description,
        price=price,
        preparation=preparation,
    )

    return RedirectResponse(
        url="/diagnostics",
        status_code=303
    )


# =========================
# DIAGNOSTICS - UPDATE
# =========================

@router.get("/diagnostics/{diagnostic_id}/edit")
def diagnostic_edit_page(
    request: Request,
    diagnostic_id: int
):
    clinic_id = get_user_clinic_id(request)

    diagnostic = get_diagnostic_by_id(
        diagnostic_id=diagnostic_id,
        clinic_id=clinic_id
    )

    if diagnostic is None:
        raise HTTPException(
            status_code=404,
            detail="Diagnostika topilmadi yoki sizda ruxsat yo'q"
        )

    return templates.TemplateResponse(
        request=request,
        name="diagnostic_edit.html",
        context={
            "diagnostic": diagnostic
        }
    )


@router.post("/diagnostics/{diagnostic_id}/edit")
def diagnostic_edit(
    request: Request,
    diagnostic_id: int,
    name: str = Form(...),
    category: str = Form(""),
    description: str = Form(""),
    price: float = Form(0),
    preparation: str = Form(""),
):
    clinic_id = get_user_clinic_id(request)

    diagnostic = get_diagnostic_by_id(
        diagnostic_id=diagnostic_id,
        clinic_id=clinic_id
    )

    if diagnostic is None:
        raise HTTPException(
            status_code=404,
            detail="Diagnostika topilmadi yoki sizda ruxsat yo'q"
        )

    update_diagnostic(
        diagnostic_id=diagnostic_id,
        name=name,
        category=category,
        description=description,
        price=price,
        preparation=preparation,
        clinic_id=clinic_id
    )

    return RedirectResponse(
        url="/diagnostics",
        status_code=303
    )


# =========================
# DIAGNOSTICS - DELETE
# =========================

@router.post("/diagnostics/{diagnostic_id}/delete")
def diagnostic_delete(
    request: Request,
    diagnostic_id: int
):
    clinic_id = get_user_clinic_id(request)

    diagnostic = get_diagnostic_by_id(
        diagnostic_id=diagnostic_id,
        clinic_id=clinic_id
    )

    if diagnostic is None:
        raise HTTPException(
            status_code=404,
            detail="Diagnostika topilmadi yoki sizda ruxsat yo'q"
        )

    delete_diagnostic(
        diagnostic_id=diagnostic_id,
        clinic_id=clinic_id
    )

    return RedirectResponse(
        url="/diagnostics",
        status_code=303
    )