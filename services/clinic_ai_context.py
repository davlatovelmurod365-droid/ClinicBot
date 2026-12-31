
from repositories.doctor_repository import get_all_doctors
from repositories.specialty_repository import get_all_specialties
from repositories.laboratory_repository import get_all_laboratory
from repositories.diagnostics_repository import get_all_diagnostics
from repositories.treatment_repository import get_all_treatment
from repositories.operations_repository import get_all_operations
from repositories.clinic_settings_repository import get_clinic_settings


# AI uchun ruxsat etilgan bo'limlar
ALLOWED_SECTIONS = {
    "all",
    "clinic",
    "doctors",
    "laboratory",
    "diagnostics",
    "treatment",
    "operations",
}


def rows_to_dicts(columns, rows):
    """SQL natijalarini lug'atlar ro'yxatiga aylantiradi."""
    if not columns or not rows:
        return []

    return [
        dict(zip(columns, row))
        for row in rows
    ]


def value_or_default(value):
    """Bo'sh qiymatlarni tushunarli matnga almashtiradi."""
    if value is None or value == "":
        return "Ma'lumot mavjud emas"

    return str(value)


def add_clinic_context(context_parts, clinic_id):
    """Faqat so'ralgan klinikaning umumiy ma'lumotlarini oladi."""

    clinic = get_clinic_settings(clinic_id)

    if not clinic:
        raise ValueError(
            f"clinic_id={clinic_id} bo'yicha klinika topilmadi."
        )

    (
        clinic_id_db,
        clinic_name,
        clinic_phone,
        clinic_address,
        clinic_hours
    ) = clinic[:5]

    # Bazadan qaytgan ID so'ralgan ID bilan mos bo'lishi shart.
    if clinic_id_db != clinic_id:
        raise ValueError("Klinika ID mosligi tekshiruvidan o'tmadi.")

    context_parts.append(
        f"""
KLINIKA MA'LUMOTLARI:
Klinika nomi: {value_or_default(clinic_name)}
Telefon raqami: {value_or_default(clinic_phone)}
Manzil: {value_or_default(clinic_address)}
Ish vaqti: {value_or_default(clinic_hours)}
"""
    )


def add_doctors_context(context_parts, clinic_id):
    """Shifokorlar va mutaxassisliklar."""

    columns, rows = get_all_specialties(clinic_id)
    specialties = rows_to_dicts(columns, rows)

    context_parts.append("MUTAXASSISLIKLAR:")

    if specialties:
        for item in specialties:
            name = item.get("name")
            if name:
                context_parts.append(f"- {name}")
    else:
        context_parts.append("Mutaxassisliklar mavjud emas.")

    columns, rows = get_all_doctors(clinic_id)
    doctors = rows_to_dicts(columns, rows)

    context_parts.append("\nSHIFOKORLAR:")

    if doctors:
        for doctor in doctors:
            context_parts.append(
                f"""
- Ism: {value_or_default(doctor.get('full_name'))}
- Mutaxassislik: {value_or_default(doctor.get('specialty'))}
- Tajriba: {value_or_default(doctor.get('experience'))} yil
- Telefon: {value_or_default(doctor.get('phone'))}
- Ish kunlari: {value_or_default(doctor.get('working_days'))}
- Ish vaqti: {value_or_default(doctor.get('working_hours'))}
- Konsultatsiya narxi: {value_or_default(doctor.get('consultation_price'))} so'm
"""
            )
    else:
        context_parts.append("Shifokorlar mavjud emas.")


def add_service_context(
    context_parts,
    clinic_id,
    repository_function,
    section_title,
    include_duration=False
):
    """Laboratoriya, diagnostika va muolaja ma'lumotlarini yig'adi."""

    columns, rows = repository_function(clinic_id)
    items = rows_to_dicts(columns, rows)

    context_parts.append(f"\n{section_title}:")

    if not items:
        context_parts.append("Ushbu bo'limda ma'lumot mavjud emas.")
        return

    for item in items:
        service_text = f"""
- Nomi: {value_or_default(item.get('name'))}
- Kategoriya: {value_or_default(item.get('category'))}
- Tavsif: {value_or_default(item.get('description'))}
- Narxi: {value_or_default(item.get('price'))}
"""

        if include_duration:
            service_text += (
                f"- Davomiyligi: "
                f"{value_or_default(item.get('duration'))}\n"
            )

        preparation = item.get("preparation")
        if preparation:
            service_text += f"- Tayyorlanish: {preparation}\n"

        context_parts.append(service_text)


def get_clinic_ai_context(
    clinic_id: int,
    section: str = "all"
) -> str:
    """
    AI uchun faqat kerakli klinika bo'limi ma'lumotlarini tayyorlaydi.

    section qiymatlari:
    all, clinic, doctors, laboratory,
    diagnostics, treatment, operations
    """

    # 1. Klinikani tekshirish
    if clinic_id is None:
        raise ValueError("clinic_id ko'rsatilmagan!")

    if not isinstance(clinic_id, int) or clinic_id <= 0:
        raise ValueError("clinic_id noto'g'ri!")

    # 2. Bo'limni tekshirish
    section = section.strip().lower()

    if section not in ALLOWED_SECTIONS:
        raise ValueError("AI uchun noma'lum bo'lim tanlandi.")

    context_parts = []

    # 3. Faqat kerakli bo'limni olish
    if section in ("all", "clinic"):
        add_clinic_context(context_parts, clinic_id)

    if section in ("all", "doctors"):
        add_doctors_context(context_parts, clinic_id)

    if section in ("all", "laboratory"):
        add_service_context(
            context_parts,
            clinic_id,
            get_all_laboratory,
            "LABORATORIYA TAHLILLARI"
        )

    if section in ("all", "diagnostics"):
        add_service_context(
            context_parts,
            clinic_id,
            get_all_diagnostics,
            "DIAGNOSTIKA XIZMATLARI"
        )

    if section in ("all", "treatment"):
        add_service_context(
            context_parts,
            clinic_id,
            get_all_treatment,
            "MUOLAJALAR",
            include_duration=True
        )

    if section in ("all", "operations"):
        add_service_context(
            context_parts,
            clinic_id,
            get_all_operations,
            "OPERATSIYALAR",
            include_duration=True
        )

    return "\n".join(context_parts)
