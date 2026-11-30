
from fastapi import APIRouter, Form, HTTPException
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates

from repositories.laboratory_repository import (
    get_all_laboratory,
    get_laboratory_by_id,
    create_laboratory,
    update_laboratory,
    delete_laboratory,
)

router = APIRouter()


# =================================
# FOYDALANUVCHI KLINIKASINI ANIQLASH
# =================================

def get_user_clinic_id(request: Request):
    role = request.session.get("role")

    if role == "platform_admin":
        return None

    if role in ("clinic_admin", "staff"):
        clinic_id = request.session.get("clinic_id")

        if clinic_id is not None:
            return int(clinic_id)

    raise HTTPException(
        status_code=403,
        detail="Ruxsat berilmagan"
    )


# =================================
# LABORATORY - READ
# =================================

@router.get("/laboratory")
def laboratory_page(request: Request):

    clinic_id = get_user_clinic_id(request)

    columns, rows = get_all_laboratory(clinic_id)

    return templates.TemplateResponse(
        request=request,
        name="laboratory.html",
        context={
            "columns": columns,
            "rows": rows
        }
    )


# =================================
# LABORATORY - CREATE PAGE
# =================================

@router.get("/laboratory/add")
def laboratory_add_page(request: Request):

    clinic_id = get_user_clinic_id(request)

    return templates.TemplateResponse(
        request=request,
        name="laboratory_add.html",
        context={
            "clinic_id": clinic_id
        }
    )


# =================================
# LABORATORY - CREATE
# =================================

@router.post("/laboratory/add")
def laboratory_add(
    request: Request,
    name: str = Form(...),
    category: str = Form(...),
    description: str = Form(""),
    price: float = Form(...),
    preparation: str = Form(""),
    clinic_id: int | None = Form(None),
):

    user_clinic_id = get_user_clinic_id(request)

    # Platform admin klinikani o'zi tanlaydi
    if user_clinic_id is None:
        if clinic_id is None or clinic_id <= 0:
            raise HTTPException(
                status_code=400,
                detail="Klinikani tanlang"
            )

        target_clinic_id = clinic_id

    # Clinic admin va staff faqat o'z klinikasiga yozadi
    else:
        target_clinic_id = user_clinic_id

    print("\n===== LABORATORY ADD DEBUG =====")
    print("ROLE:", request.session.get("role"))
    print("USER CLINIC ID:", user_clinic_id)
    print("FORM CLINIC ID:", clinic_id)
    print("TARGET CLINIC ID:", target_clinic_id)

    try:
        result = create_laboratory(
            clinic_id=target_clinic_id,
            name=name.strip(),
            category=category.strip(),
            description=description.strip(),
            price=price,
            preparation=preparation.strip(),
        )
        print("DATABASE INSERT RESULT:", result)

    except Exception as error:
        print("DATABASE INSERT ERROR:", repr(error))
        raise

    print("===== END DEBUG =====\n")

    return RedirectResponse(
        url="/laboratory",
        status_code=303
    )


# =================================
# LABORATORY - EDIT PAGE
# =================================

@router.get("/laboratory/edit/{laboratory_id}")
def laboratory_edit_page(
    request: Request,
    laboratory_id: int
):

    clinic_id = get_user_clinic_id(request)

    laboratory = get_laboratory_by_id(
        laboratory_id,
        clinic_id
    )

    if laboratory is None:
        raise HTTPException(
            status_code=404,
            detail="Laboratoriya tahlili topilmadi"
        )

    return templates.TemplateResponse(
        request=request,
        name="laboratory_edit.html",
        context={
            "laboratory": laboratory
        }
    )


# =================================
# LABORATORY - UPDATE
# =================================

@router.post("/laboratory/edit/{laboratory_id}")
def laboratory_edit(
    request: Request,
    laboratory_id: int,
    name: str = Form(...),
    category: str = Form(...),
    description: str = Form(""),
    price: float = Form(...),
    preparation: str = Form(""),
):

    clinic_id = get_user_clinic_id(request)

    laboratory = get_laboratory_by_id(
        laboratory_id,
        clinic_id
    )

    if laboratory is None:
        raise HTTPException(
            status_code=404,
            detail="Laboratoriya tahlili topilmadi"
        )

    update_laboratory(
        laboratory_id=laboratory_id,
        clinic_id=clinic_id,
        name=name.strip(),
        category=category.strip(),
        description=description.strip(),
        price=price,
        preparation=preparation.strip(),
    )

    return RedirectResponse(
        url="/laboratory",
        status_code=303
    )


# =================================
# LABORATORY - DELETE
# =================================

@router.post("/laboratory/delete/{laboratory_id}")
def laboratory_delete(
    request: Request,
    laboratory_id: int
):

    clinic_id = get_user_clinic_id(request)

    laboratory = get_laboratory_by_id(
        laboratory_id,
        clinic_id
    )

    if laboratory is None:
        raise HTTPException(
            status_code=404,
            detail="Laboratoriya tahlili topilmadi"
        )

    delete_laboratory(
        laboratory_id,
        clinic_id
    )

    return RedirectResponse(
        url="/laboratory",
        status_code=303
    )
