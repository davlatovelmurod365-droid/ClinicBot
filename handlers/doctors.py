from aiogram import Router
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

from keyboards import get_main_menu
from repositories.doctor_repository import (
    get_doctors_by_clinic,
    get_doctors_by_specialty,
)
from repositories.specialty_repository import get_specialties_by_clinic
from services.complaints import get_complaints
from services.message_utils import split_message
from services.translation_service import (
    SPECIALTY_NAMES,
    format_money,
    get_specialty_name,
    get_text,
    get_text_filter,
    get_user_language,
    translate_days,
)

router = Router()

# Namunaviy klinikalar: shikoyatlar ro'yxati va "ma'lumotlar namunaviy"
# eslatmasi faqat ularga yozilgan, boshqa klinikalarda ko'rsatilmaydi.
DEMO_CLINIC_IDS = {1, 2}


# ==========================================================
# KLINIKANING O'Z MUTAXASSISLIKLARI
# ==========================================================

def get_clinic_specialties(clinic_id):
    """
    Faqat shu klinikaning mutaxassisliklari (bazadan).

    Shifokorga yozilgan, lekin mutaxassisliklar ro'yxatiga kiritilmagan
    yo'nalishlar ham qo'shiladi, aks holda shifokor botda ko'rinmay qoladi.
    """
    if clinic_id is None:
        return []

    columns, rows = get_specialties_by_clinic(clinic_id)
    names = [dict(zip(columns, row))["name"] for row in rows]

    columns, rows = get_doctors_by_clinic(clinic_id)
    names += [dict(zip(columns, row))["specialty"] for row in rows]

    return list(dict.fromkeys(name for name in names if name))


def find_specialty(text, clinic_id):
    """Istalgan tildagi tugma matnidan bazadagi mutaxassislik nomini topadi."""
    if not text:
        return None

    for name in get_clinic_specialties(clinic_id):
        if text in (name, *SPECIALTY_NAMES.get(name, {}).values()):
            return name

    return None


async def is_clinic_specialty(message: Message):
    """Topilgan nom handlerga "specialty" nomi bilan beriladi."""
    name = find_specialty(
        message.text, getattr(message.bot, "clinic_id", None)
    )

    return {"specialty": name} if name else False


def get_doctors_menu(clinic_id, language):
    names = get_clinic_specialties(clinic_id)

    keyboard = [
        [
            KeyboardButton(text=get_specialty_name(name, language))
            for name in names[index:index + 2]
        ]
        for index in range(0, len(names), 2)
    ]
    keyboard.append([KeyboardButton(text=get_text(language, "back_main"))])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder=get_text(language, "select_specialty"),
    )


# ==========================================================
# SHIFOKORLAR BO'LIMINI OCHISH
# ==========================================================

@router.message(get_text_filter("doctors"))
async def show_doctors(message: Message):
    language = get_user_language(message)
    clinic_id = getattr(message.bot, "clinic_id", None)

    if not get_clinic_specialties(clinic_id):
        await message.answer(
            get_text(language, "no_doctors"),
            reply_markup=get_main_menu(clinic_id, language),
        )
        return

    await message.answer(
        f"{get_text(language, 'doctors_title')}\n\n"
        f"{get_text(language, 'select_specialty_prompt')}",
        reply_markup=get_doctors_menu(clinic_id, language),
    )


# ==========================================================
# TANLANGAN MUTAXASSISLIK HAQIDA MA'LUMOT
# ==========================================================

def format_doctor(doctor, language):
    not_specified = get_text(language, "not_specified")
    experience = doctor["experience"]

    if experience is None:
        experience_text = not_specified
    else:
        experience_text = f"{experience} {get_text(language, 'years')}"

    days = translate_days(doctor["working_days"] or not_specified, language)

    return (
        f"👨‍⚕️ {doctor['full_name'] or not_specified}\n\n"
        f"💼 {get_text(language, 'experience')}: {experience_text}\n"
        f"📅 {get_text(language, 'working_days')}: {days}\n"
        f"🕒 {get_text(language, 'working_time')}: "
        f"{doctor['working_hours'] or not_specified}\n"
        f"💰 {get_text(language, 'consultation_price')}: "
        f"{format_money(doctor['consultation_price'], language)}\n"
    )


@router.message(is_clinic_specialty)
async def show_specialty_info(message: Message, specialty: str):
    language = get_user_language(message)
    clinic_id = message.bot.clinic_id
    is_demo = clinic_id in DEMO_CLINIC_IDS

    columns, rows = get_doctors_by_specialty(specialty, clinic_id=clinic_id)
    doctors = [dict(zip(columns, row)) for row in rows]

    response = f"🩺 {get_specialty_name(specialty, language).upper()}\n\n"
    complaints = get_complaints(specialty, language) if is_demo else []

    if complaints:
        response += f"{get_text(language, 'complaints')}\n"
        response += "".join(f"• {item}\n" for item in complaints) + "\n"

    if doctors:
        response += f"{get_text(language, 'clinic_specialists')}\n\n"
        response += "\n━━━━━━━━━━━━━━\n\n".join(
            f"{index}. {format_doctor(doctor, language)}"
            for index, doctor in enumerate(doctors, start=1)
        )
    else:
        response += f"{get_text(language, 'no_doctors_in_specialty')}\n"

    if is_demo:
        response += f"\n{get_text(language, 'demo_note')}"

    for part in split_message(response):
        await message.answer(
            part, reply_markup=get_doctors_menu(clinic_id, language)
        )


# ==========================================================
# BOSH MENYUGA QAYTISH
# ==========================================================

@router.message(get_text_filter("back_main"))
async def back_to_main(message: Message):
    clinic_id = getattr(
        message.bot,
        "clinic_id",
        None
    )

    language = get_user_language(message)

    clinic_menu = get_main_menu(
        clinic_id,
        language
    )

    main_menu_text = get_text(
        language,
        "main_menu",
        "Asosiy menyuga qaytdingiz."
    )

    select_prompt = get_text(
        language,
        "select_section",
        "Kerakli bo'limni tanlang:"
    )

    await message.answer(
        f"{main_menu_text}\n{select_prompt}",
        reply_markup=clinic_menu
    )
