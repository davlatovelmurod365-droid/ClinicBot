from fastapi import APIRouter, Form, HTTPException
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates

from repositories.operations_repository import (
    get_all_operations,
    get_operation_by_id,
    create_operation,
    update_operation,
    delete_operation,
)

router = APIRouter()


# =========================
# CLINIC ID
# =========================

def get_user_clinic_id(request: Request):
    role = request.session.get("role")

    if role == "platform_admin":
        return None

    clinic_id = request.session.get("clinic_id")

    if clinic_id is None:
        raise HTTPException(status_code=403, detail="Klinika aniqlanmadi")

    return int(clinic_id)


# =========================
# OPERATIONS - READ
# =========================

@router.get("/operations")
def operations_page(request: Request):

    clinic_id = get_user_clinic_id(request)

    columns, rows = get_all_operations(clinic_id)

    return templates.TemplateResponse(
        request=request,
        name="operations.html",
        context={
            "columns": columns,
            "rows": rows
        }
    )


# =========================
# OPERATIONS - CREATE PAGE
# =========================

@router.get("/operations/add")
def operations_add_page(request: Request):

    get_user_clinic_id(request)

    return templates.TemplateResponse(
        request=request,
        name="operations_add.html",
        context={}
    )


# =========================
# OPERATIONS - CREATE
# =========================

@router.post("/operations/add")
def operations_add(
    request: Request,
    clinic_id: int | None = Form(None),
    name: str = Form(...),
    category: str = Form(...),
    description: str = Form(""),
    price: float = Form(...),
    duration: str = Form(...),
    preparation: str = Form(""),
):

    user_clinic_id = get_user_clinic_id(request)

    # Platform admin klinikani o'zi tanlaydi
    if user_clinic_id is None:
        if clinic_id is None:
            raise HTTPException(
                status_code=400,
                detail="Klinika ID kiritilishi kerak"
            )
        actual_clinic_id = clinic_id

    # Klinik admin faqat o'z klinikasiga qo'shadi
    else:
        actual_clinic_id = user_clinic_id

    create_operation(
        clinic_id=actual_clinic_id,
        name=name,
        category=category,
        description=description,
        price=price,
        duration=duration,
        preparation=preparation,
    )

    return RedirectResponse(
        url="/operations",
        status_code=303
    )


# =========================
# OPERATIONS - EDIT PAGE
# =========================

@router.get("/operations/edit/{operation_id}")
def operations_edit_page(
    request: Request,
    operation_id: int
):

    clinic_id = get_user_clinic_id(request)

    operation = get_operation_by_id(
        operation_id,
        clinic_id
    )

    if operation is None:
        raise HTTPException(status_code=404, detail="Operatsiya topilmadi")

    return templates.TemplateResponse(
        request=request,
        name="operations_edit.html",
        context={
            "operation": operation
        }
    )


# =========================
# OPERATIONS - UPDATE
# =========================

@router.post("/operations/edit/{operation_id}")
def operations_edit(
    request: Request,
    operation_id: int,
    clinic_id: int | None = Form(None),
    name: str = Form(...),
    category: str = Form(...),
    description: str = Form(""),
    price: float = Form(...),
    duration: str = Form(...),
    preparation: str = Form(""),
):

    user_clinic_id = get_user_clinic_id(request)

    # Avval operatsiya foydalanuvchiga tegishli ekanini tekshiramiz
    existing_operation = get_operation_by_id(
        operation_id,
        user_clinic_id
    )

    if existing_operation is None:
        raise HTTPException(status_code=404, detail="Operatsiya topilmadi")

    # Platform admin
    if user_clinic_id is None:
        if clinic_id is None:
            raise HTTPException(
                status_code=400,
                detail="Klinika ID kiritilishi kerak"
            )
        actual_clinic_id = clinic_id

    # Klinik admin klinikani o'zgartira olmaydi
    else:
        actual_clinic_id = user_clinic_id

    update_operation(
        operation_id=operation_id,
        clinic_id=actual_clinic_id,
        name=name,
        category=category,
        description=description,
        price=price,
        duration=duration,
        preparation=preparation,
        scope_clinic_id=user_clinic_id,
    )

    return RedirectResponse(
        url="/operations",
        status_code=303
    )


# =========================
# OPERATIONS - DELETE
# =========================

@router.post("/operations/delete/{operation_id}")
def operations_delete(
    request: Request,
    operation_id: int
):

    clinic_id = get_user_clinic_id(request)

    operation = get_operation_by_id(
        operation_id,
        clinic_id
    )

    if operation is None:
        raise HTTPException(status_code=404, detail="Operatsiya topilmadi")

    delete_operation(
        operation_id,
        clinic_id
    )

    return RedirectResponse(
        url="/operations",
        status_code=303
    )