
from fastapi import APIRouter, Form, Depends, HTTPException
from starlette.requests import Request
from fastapi.responses import RedirectResponse

from web_templates import templates
from auth import require_platform_admin

from repositories.clinic_repository import (
    get_all_clinics,
    get_clinic_by_id,
    create_clinic,
    update_clinic,
    delete_clinic,
)

from repositories.clinic_settings_repository import (
    create_default_bot_settings,
    get_clinic_settings,
    get_clinic_ai_status,
    update_clinic_ai_status,
)


# Faqat platform_admin kirishi mumkin
router = APIRouter(
    dependencies=[Depends(require_platform_admin)]
)


# =========================
# CLINICS
# =========================

@router.get("/clinics")
def clinics(request: Request):
    columns, rows = get_all_clinics()

    # Har bir klinikaning AI holatini olish
    ai_statuses = {}

    for row in rows:
        clinic_id = row[0]
        ai_statuses[clinic_id] = get_clinic_ai_status(clinic_id)

    return templates.TemplateResponse(
        request=request,
        name="clinics.html",
        context={
            "columns": columns,
            "rows": rows,
            "ai_statuses": ai_statuses,
        }
    )


@router.get("/clinics/add")
def add_clinic_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="clinic_add.html",
        context={}
    )


@router.post("/clinics/add")
def add_clinic(
    name: str = Form(...),
    phone: str = Form(...),
    address: str = Form(...),
    working_hours: str = Form(...),
):
    create_clinic(
        name=name,
        phone=phone,
        address=address,
        working_hours=working_hours,
    )

    return RedirectResponse(
        url="/clinics",
        status_code=303
    )


@router.get("/clinics/{clinic_id}/edit")
def edit_clinic_page(request: Request, clinic_id: int):
    clinic = get_clinic_by_id(clinic_id)

    if clinic is None:
        raise HTTPException(status_code=404, detail="Klinika topilmadi")

    return templates.TemplateResponse(
        request=request,
        name="clinic_edit.html",
        context={"clinic": clinic}
    )


@router.post("/clinics/{clinic_id}/edit")
def edit_clinic(
    clinic_id: int,
    name: str = Form(...),
    phone: str = Form(...),
    address: str = Form(...),
    working_hours: str = Form(...),
):
    clinic = get_clinic_settings(clinic_id)

    if clinic is None:
        raise HTTPException(status_code=404, detail="Klinika topilmadi")

    # Bu formada xarita maydonlari yo'q. Ular o'chib ketmasligi uchun
    # bazadagi hozirgi qiymatlar qayta beriladi.
    update_clinic(
        clinic_id=clinic_id,
        name=name,
        phone=phone,
        address=address,
        working_hours=working_hours,
        latitude=clinic[6],
        longitude=clinic[7],
        landmark=clinic[8],
        google_maps_url=clinic[9],
        yandex_maps_url=clinic[10],
    )

    return RedirectResponse(
        url="/clinics",
        status_code=303
    )


@router.post("/clinics/{clinic_id}/delete")
def delete_clinic_route(clinic_id: int):
    try:
        delete_clinic(clinic_id)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))

    return RedirectResponse(
        url="/clinics",
        status_code=303
    )


# =========================
# PLATFORM ADMIN - AI ON/OFF
# =========================

@router.post("/clinics/{clinic_id}/ai")
def toggle_clinic_ai(
    clinic_id: int,
    ai_enabled: bool = Form(...),
):
    # Klinikani tekshirish
    clinic = get_clinic_by_id(clinic_id)

    if clinic is None:
        raise HTTPException(status_code=404, detail="Klinika topilmadi")

    # Bot sozlamalari mavjud bo'lmasa yaratish
    create_default_bot_settings(clinic_id)

    # AI holatini yangilash
    update_clinic_ai_status(
        clinic_id=clinic_id,
        ai_enabled=ai_enabled,
    )

    return RedirectResponse(
        url="/clinics",
        status_code=303
    )
