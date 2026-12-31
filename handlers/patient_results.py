
from aiogram import Router, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)

from database import fetch_all, fetch_one, execute_query
from keyboards import get_main_menu
from services.message_utils import split_message
from services.translation_service import (
    get_text,
    get_text_filter,
    get_user_language,
)


router = Router()


# =====================================
# KEYBOARDS
# =====================================

def get_contact_keyboard(language):
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(
                text=get_text(language, "share_phone"), request_contact=True
            )],
            [KeyboardButton(text=get_text(language, "back_main"))],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


# =====================================
# NATIJALAR MENYUSINI YARATISH
# =====================================

def create_results_menu(results, language):

    keyboard = []

    # SELECT tartibida:
    # row[0] = id
    # row[1] = test_name
    test_names = sorted({
        str(row[1]).strip()
        for row in results
        if row[1]
    })

    for index in range(0, len(test_names), 2):

        keyboard.append([
            KeyboardButton(text=f"🧪 {name}")
            for name in test_names[index:index + 2]
        ])

    keyboard.append([
        KeyboardButton(text=get_text(language, "results_history"))
    ])

    keyboard.append([
        KeyboardButton(text=get_text(language, "back_main"))
    ])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True
    )


# =====================================
# TELEFON RAQAM NORMALIZATSIYASI
# =====================================

def normalize_phone(phone: str):

    digits = "".join(
        character
        for character in phone
        if character.isdigit()
    )

    if len(digits) == 9:
        digits = "998" + digits

    return digits


# =====================================
# BEMORNI TELEGRAM ID VA CLINIC ID ORQALI TOPISH
# =====================================

def get_patient_by_telegram_id(telegram_id, clinic_id):

    return fetch_one(
        """
        SELECT id, clinic_id, full_name, phone, telegram_id
        FROM patients
        WHERE telegram_id = %s
          AND clinic_id = %s
        """,
        (telegram_id, clinic_id)
    )


# =====================================
# TELEFON BO'YICHA BEMOR QIDIRISH
# =====================================

def find_patient_by_phone(phone, clinic_id):

    normalized_phone = normalize_phone(phone)

    patients = fetch_all(
        """
        SELECT id, clinic_id, full_name, phone, telegram_id
        FROM patients
        WHERE clinic_id = %s
          AND phone IS NOT NULL
        """,
        (clinic_id,)
    )

    matches = []

    for patient in patients:

        patient_phone = normalize_phone(
            patient[3] or ""
        )

        if patient_phone == normalized_phone:
            matches.append(patient)

    return matches


# =====================================
# TELEGRAM ID BOG'LASH
# =====================================

def link_patient_telegram(patient_id, clinic_id, telegram_id):

    return execute_query(
        """
        UPDATE patients
        SET telegram_id = %s
        WHERE id = %s
          AND clinic_id = %s
          AND (telegram_id IS NULL OR telegram_id = %s)
        """,
        (
            telegram_id,
            patient_id,
            clinic_id,
            telegram_id
        )
    )


# =====================================
# BEMOR NATIJALARINI OLISH
# =====================================

def get_patient_results(patient_id, clinic_id):

    return fetch_all(
        """
        SELECT
            id,
            test_name,
            result_text,
            result_date,
            doctor_name
        FROM patient_results
        WHERE patient_id = %s
          AND clinic_id = %s
        ORDER BY result_date DESC, id DESC
        """,
        (patient_id, clinic_id)
    )


# =====================================
# NATIJALAR MENYUSI
# =====================================

@router.message(get_text_filter("patient_results"))
async def show_results_menu(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    if clinic_id is None:
        await message.answer(get_text(language, "clinic_not_found"))
        return

    patient = get_patient_by_telegram_id(
        message.from_user.id,
        clinic_id
    )

    if not patient:

        await message.answer(
            f"{get_text(language, 'results_title')}\n\n"
            f"{get_text(language, 'confirm_phone')}",
            reply_markup=get_contact_keyboard(language)
        )
        return

    patient_id = patient[0]

    results = get_patient_results(
        patient_id,
        clinic_id
    )

    if not results:

        await message.answer(
            get_text(language, "no_results"),
            reply_markup=get_main_menu(clinic_id, language)
        )
        return

    await message.answer(
        f"{get_text(language, 'results_title')}\n\n"
        f"{get_text(language, 'select_test')}",
        reply_markup=create_results_menu(results, language)
    )


# =====================================
# TELEFON KONTAKTINI QABUL QILISH
# =====================================

@router.message(F.contact)
async def receive_contact(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    if clinic_id is None:
        await message.answer(get_text(language, "clinic_not_found"))
        return

    contact = message.contact
    telegram_id = message.from_user.id

    clinic_menu = get_main_menu(clinic_id, language)

    # Faqat foydalanuvchining o'z kontakti qabul qilinadi.
    # user_id bo'lmagan kontakt ham rad etiladi: uni telefon kitobidan
    # birovning raqami bilan yuborish mumkin.
    if contact.user_id != telegram_id:

        await message.answer(
            get_text(language, "wrong_contact"),
            reply_markup=get_contact_keyboard(language)
        )
        return

    matches = find_patient_by_phone(
        contact.phone_number,
        clinic_id
    )

    if len(matches) == 0:

        await message.answer(
            f"{get_text(language, 'phone_not_found')}\n\n"
            f"{get_text(language, 'contact_admin')}",
            reply_markup=clinic_menu
        )
        return

    if len(matches) > 1:

        await message.answer(
            f"{get_text(language, 'duplicate_phone')}\n\n"
            f"{get_text(language, 'contact_admin')}",
            reply_markup=clinic_menu
        )
        return

    patient = matches[0]

    (
        patient_id,
        patient_clinic_id,
        full_name,
        db_phone,
        existing_telegram_id
    ) = patient

    if existing_telegram_id and existing_telegram_id != telegram_id:

        await message.answer(
            f"⚠️ {get_text(language, 'already_linked')}\n\n"
            f"{get_text(language, 'contact_admin')}",
            reply_markup=clinic_menu
        )
        return

    linked = link_patient_telegram(
        patient_id,
        clinic_id,
        telegram_id
    )

    if linked == 0:

        await message.answer(
            get_text(language, "link_failed"),
            reply_markup=clinic_menu
        )
        return

    results = get_patient_results(
        patient_id,
        clinic_id
    )

    if results:
        reply_markup = create_results_menu(results, language)
        next_step = get_text(language, "select_test")
    else:
        reply_markup = clinic_menu
        next_step = get_text(language, "no_results")

    response_text = (
        f"{get_text(language, 'account_linked')}\n\n"
        f"👤 {get_text(language, 'patient')}: {full_name}\n\n"
        f"{next_step}"
    )

    await message.answer(
        response_text,
        reply_markup=reply_markup
    )


# =====================================
# TANLANGAN TAHLIL NATIJASI
# =====================================

@router.message(F.text.startswith("🧪 "))
async def show_selected_test(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    if clinic_id is None:
        return

    patient = get_patient_by_telegram_id(
        message.from_user.id,
        clinic_id
    )

    if not patient:
        return

    patient_id = patient[0]

    selected_test = message.text.removeprefix("🧪 ").strip()

    results = fetch_all(
        """
        SELECT
            test_name,
            result_text,
            result_date,
            doctor_name
        FROM patient_results
        WHERE patient_id = %s
          AND clinic_id = %s
          AND test_name = %s
        ORDER BY result_date DESC, id DESC
        """,
        (
            patient_id,
            clinic_id,
            selected_test
        )
    )

    if not results:
        return

    for result in results:

        test_name, result_text, result_date, doctor_name = result

        date_text = (
            result_date.strftime("%d.%m.%Y")
            if result_date else get_text(language, "not_specified")
        )

        result_message = (
            f"🧪 {test_name}\n\n"
            f"📅 {get_text(language, 'result_date')}: {date_text}\n\n"
            f"📋 {get_text(language, 'result')}:\n{result_text}\n\n"
            f"👨‍⚕️ {get_text(language, 'doctor')}: {doctor_name or get_text(language, 'not_specified')}"
        )

        for part in split_message(result_message):
            await message.answer(part)


# =====================================
# NATIJALAR TARIXI
# =====================================

@router.message(get_text_filter("results_history"))
async def results_history(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    if clinic_id is None:
        return

    patient = get_patient_by_telegram_id(
        message.from_user.id,
        clinic_id
    )

    if not patient:

        await message.answer(
            get_text(language, "confirm_phone"),
            reply_markup=get_contact_keyboard(language)
        )
        return

    results = get_patient_results(
        patient[0],
        clinic_id
    )

    if not results:

        await message.answer(
            get_text(language, "no_results")
        )
        return

    history_text = get_text(language, "history_title") + "\n\n"

    for result in results:

        _, test_name, result_text, result_date, doctor_name = result

        date_text = (
            result_date.strftime("%d.%m.%Y")
            if result_date else get_text(language, "not_specified")
        )

        history_text += (
            f"🧪 {test_name}\n"
            f"📅 {date_text}\n"
            f"📋 {result_text}\n"
            f"👨‍⚕️ {doctor_name or get_text(language, 'not_specified')}\n\n"
        )

    for part in split_message(history_text):
        await message.answer(part)


# =====================================
# BOSH MENYUGA QAYTISH
# =====================================

@router.message(get_text_filter("back_main"))
async def back_to_main(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    await message.answer(
        get_text(language, "main_menu"),
        reply_markup=get_main_menu(clinic_id, language)
    )
