import logging
import re
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo

from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import fetch_all, get_connection
from repositories.doctor_repository import (
    get_doctors_by_clinic,
    get_doctors_by_specialty,
)
from keyboards import get_main_menu
from repositories.appointment_repository import create_appointment
from repositories.payment_repository import complete_demo_payment
from services.message_utils import split_message
from services.features import appointments_enabled, demo_payment_enabled
from services.translation_service import (
    format_date,
    format_money,
    get_prefix_filter,
    get_specialty_name,
    get_text,
    get_text_filter,
    get_user_language,
    translate_days,
)

logger = logging.getLogger(__name__)

router = Router()

TIME_SLOT_MINUTES = 30

# Bemorga shuncha kun oldinga, eng ko'pi shuncha bo'sh kun tugmasi chiqadi.
BOOKING_DAYS_AHEAD = 30
MAX_DAY_BUTTONS = 10
TIMEZONE = ZoneInfo("Asia/Tashkent")


# =====================================
# FSM HOLATLARI
# =====================================

class AppointmentStates(StatesGroup):
    specialty = State()
    doctor = State()
    appointment_date = State()
    appointment_time = State()
    patient_name = State()
    patient_phone = State()
    confirmation = State()
    my_appointments = State()


# =====================================
# YORDAMCHI FUNKSIYALAR
# =====================================

def make_keyboard(items, language, columns=2):
    keyboard = [
        [KeyboardButton(text=item) for item in items[index:index + columns]]
        for index in range(0, len(items), columns)
    ]
    keyboard.append([KeyboardButton(text=get_text(language, "booking_back"))])

    return build_keyboard(keyboard)


def build_keyboard(keyboard):
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
    )


def make_phone_keyboard(language):
    return build_keyboard([
        [KeyboardButton(
            text=get_text(language, "share_my_phone"), request_contact=True
        )],
        [KeyboardButton(text=get_text(language, "booking_back"))],
    ])


def make_confirmation_keyboard(language):
    return build_keyboard([
        [KeyboardButton(text=get_text(language, "booking_confirm"))],
        [KeyboardButton(text=get_text(language, "booking_discard"))],
    ])


def make_after_booking_keyboard(appointment_id, language):
    prefix = get_text(language, "demo_payment_prefix")

    return build_keyboard([
        [KeyboardButton(text=f"{prefix}{appointment_id}")],
        [KeyboardButton(text=get_text(language, "my_appointments"))],
        [KeyboardButton(text=get_text(language, "back_main"))],
    ])


def get_working_weekdays(working_days):
    day_numbers = {
        "dushanba": 0,
        "seshanba": 1,
        "chorshanba": 2,
        "payshanba": 3,
        "juma": 4,
        "shanba": 5,
        "yakshanba": 6,
    }

    # "Dushanba – Juma", "Dushanba-Juma" va "Dushanba, Chorshanba"
    # ko'rinishlari qo'llab-quvvatlanadi.
    weekdays = set()

    for part in (working_days or "").lower().split(","):
        days = [
            day_numbers.get(day.strip())
            for day in re.split("[-–—]", part)
        ]

        if None in days or len(days) > 2 or days[0] > days[-1]:
            return set()

        weekdays.update(range(days[0], days[-1] + 1))

    return weekdays


def generate_time_slots(working_hours):
    # "09:00 – 16:00", "09:00-16:00" va "09:00 16:00" qabul qilinadi.
    times = re.findall(r"\d{1,2}:\d{2}", working_hours or "")

    if len(times) != 2:
        return []

    try:
        start = datetime.strptime(times[0], "%H:%M").time()
        end = datetime.strptime(times[1], "%H:%M").time()
    except ValueError:
        return []

    current = datetime.combine(date.today(), start)
    finish = datetime.combine(date.today(), end)
    slots = []

    while current + timedelta(minutes=TIME_SLOT_MINUTES) <= finish:
        slots.append(current.strftime("%H:%M"))
        current += timedelta(minutes=TIME_SLOT_MINUTES)

    return slots


def get_free_slots(clinic_id, doctor_id, working_days, working_hours,
                   first_day, last_day):
    """
    Ikki sana orasidagi bo'sh vaqtlar: {sana: ["09:00", ...]}.
    Bo'sh vaqti yo'q kunlar natijaga kirmaydi.
    """
    now = datetime.now(TIMEZONE)
    weekdays = get_working_weekdays(working_days)
    all_slots = generate_time_slots(working_hours)

    booked = {
        (row[0], row[1].strftime("%H:%M"))
        for row in fetch_all(
            """
            SELECT appointment_date, appointment_time
            FROM appointments
            WHERE clinic_id = %s
              AND doctor_id = %s
              AND appointment_date BETWEEN %s AND %s
              AND status <> 'cancelled'
            """,
            (clinic_id, doctor_id, first_day, last_day),
        )
    }

    free = {}

    for offset in range((last_day - first_day).days + 1):
        day = first_day + timedelta(days=offset)

        if day < now.date() or day.weekday() not in weekdays:
            continue

        slots = [
            slot for slot in all_slots
            if (day, slot) not in booked
            and (day > now.date() or slot > now.strftime("%H:%M"))
        ]

        if slots:
            free[day] = slots

    return free


def get_selected_free_slots(clinic_id, data, first_day, last_day):
    """Tanlangan shifokorning bo'sh vaqtlari."""
    return get_free_slots(
        clinic_id,
        data["selected_doctor_id"],
        data["selected_working_days"],
        data["selected_working_hours"],
        first_day,
        last_day,
    )


def parse_typed_date(text):
    """Sanani tugmasiz yozganlar uchun: 2026-12-10 yoki 10.12.2026."""
    for date_format in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime((text or "").strip(), date_format).date()
        except ValueError:
            continue

    return None


def get_patient_appointments(clinic_id, patient_telegram_id):
    query = """
        SELECT
            a.id,
            a.queue_number,
            d.full_name,
            d.specialty,
            a.appointment_date,
            a.appointment_time,
            a.consultation_price,
            a.status,
            a.payment_status
        FROM appointments AS a
        JOIN doctors AS d
          ON d.id = a.doctor_id AND d.clinic_id = a.clinic_id
        WHERE a.clinic_id = %s
          AND a.patient_telegram_id = %s
          AND a.status IN ('pending', 'confirmed')
          AND a.appointment_date >= CURRENT_DATE
        ORDER BY a.appointment_date, a.appointment_time
    """

    return fetch_all(
        query,
        (clinic_id, patient_telegram_id),
    )


def cancel_patient_appointment(clinic_id, appointment_id, patient_telegram_id):
    query = """
        UPDATE appointments
        SET status = 'cancelled'
        WHERE id = %s
          AND clinic_id = %s
          AND patient_telegram_id = %s
          AND status IN ('pending', 'confirmed')
        RETURNING id, queue_number
    """

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (appointment_id, clinic_id, patient_telegram_id),
            )
            result = cursor.fetchone()
            connection.commit()
            return result if result else None

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def booking_summary(data, language):
    """Tekshirish va saqlash xabarlaridagi umumiy qator matnlari."""
    lines = (
        ("specialty", get_specialty_name(data["selected_specialty"], language)),
        ("doctor", data["selected_doctor_name"]),
        ("result_date", format_date(
            date.fromisoformat(data["selected_date"]), language
        )),
        ("time", data["selected_time"]),
        ("full_name", data["patient_name"]),
        ("phone", data["patient_phone"]),
        ("consultation_price", format_money(data["selected_price"], language)),
    )

    return "".join(
        f"{get_text(language, key)}: {value}\n" for key, value in lines
    )


async def ask_day(message, state, language, intro):
    """Bo'sh kunlarni tugma qilib ko'rsatadi."""
    data = await state.get_data()
    today = datetime.now(TIMEZONE).date()
    free = get_selected_free_slots(
        message.bot.clinic_id, data,
        today, today + timedelta(days=BOOKING_DAYS_AHEAD),
    )

    if not free:
        await state.clear()
        await message.answer(
            get_text(language, "no_free_days"),
            reply_markup=get_main_menu(message.bot.clinic_id, language),
        )
        return

    day_options = {
        format_date(day, language): day.isoformat()
        for day in list(free)[:MAX_DAY_BUTTONS]
    }

    await state.update_data(day_options=day_options)
    await state.set_state(AppointmentStates.appointment_date)
    await message.answer(
        intro, reply_markup=make_keyboard(list(day_options), language)
    )


# =====================================
# ORQAGA / JORIY YOZILISHNI BEKOR QILISH
# =====================================

@router.message(get_text_filter("booking_back"))
async def cancel_appointment_flow(message: Message, state: FSMContext):
    await leave_booking(message, state, "booking_stopped")


@router.message(get_text_filter("booking_discard"))
async def cancel_draft(message: Message, state: FSMContext):
    await leave_booking(message, state, "booking_discarded")


async def leave_booking(message, state, text_key):
    """Jarayonni yopadi va sababini aytib, bosh menyuni qaytaradi."""
    await state.clear()

    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    await message.answer(
        get_text(language, text_key),
        reply_markup=get_main_menu(clinic_id, language),
    )


# =====================================
# QABULGA YOZILISHNI BOSHLASH
# =====================================

@router.message(get_text_filter("appointment"))
async def start_appointment(message: Message, state: FSMContext):
    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    if not appointments_enabled(clinic_id):
        await leave_booking(message, state, "booking_unavailable")
        return

    columns, rows = get_doctors_by_clinic(clinic_id)
    doctors = [dict(zip(columns, row)) for row in rows]

    specialties = list(dict.fromkeys(
        doctor["specialty"] for doctor in doctors if doctor["specialty"]
    ))

    if not specialties:
        await message.answer(get_text(language, "no_doctors"))
        return

    await state.clear()
    await state.update_data(available_specialties=specialties)
    await state.set_state(AppointmentStates.specialty)

    await message.answer(
        get_text(language, "ask_specialty"),
        reply_markup=make_keyboard([
            get_specialty_name(name, language) for name in specialties
        ], language),
    )


# =====================================
# MUTAXASSISLIK TANLASH
# =====================================

@router.message(AppointmentStates.specialty)
async def select_specialty(message: Message, state: FSMContext):
    language = get_user_language(message)
    data = await state.get_data()

    specialty = next(
        (
            name for name in data.get("available_specialties", [])
            if message.text in (name, get_specialty_name(name, language))
        ),
        None,
    )

    if specialty is None:
        await message.answer(get_text(language, "choose_from_list"))
        return

    columns, rows = get_doctors_by_specialty(
        specialty, message.bot.clinic_id
    )
    doctors = [dict(zip(columns, row)) for row in rows]

    if not doctors:
        await message.answer(get_text(language, "no_doctors_in_specialty"))
        return

    available_doctors = [
        {
            "id": doctor["id"],
            "name": doctor["full_name"],
            "working_days": doctor["working_days"],
            "working_hours": doctor["working_hours"],
            "consultation_price": doctor["consultation_price"],
        }
        for doctor in doctors
    ]

    await state.update_data(
        selected_specialty=specialty,
        available_doctors=available_doctors,
    )
    await state.set_state(AppointmentStates.doctor)

    await message.answer(
        get_text(language, "ask_doctor"),
        reply_markup=make_keyboard([
            doctor["name"] for doctor in available_doctors
        ], language),
    )


# =====================================
# SHIFOKOR TANLASH
# =====================================

@router.message(AppointmentStates.doctor)
async def select_doctor(message: Message, state: FSMContext):
    language = get_user_language(message)
    data = await state.get_data()

    doctor = next(
        (
            item for item in data.get("available_doctors", [])
            if item["name"] == message.text
        ),
        None,
    )

    if not doctor:
        await message.answer(get_text(language, "choose_from_list"))
        return

    await state.update_data(
        selected_doctor_id=doctor["id"],
        selected_doctor_name=doctor["name"],
        selected_working_days=doctor["working_days"],
        selected_working_hours=doctor["working_hours"],
        selected_price=doctor["consultation_price"],
    )

    not_specified = get_text(language, "not_specified")
    days = translate_days(doctor["working_days"] or not_specified, language)

    await ask_day(
        message, state, language,
        f"{get_text(language, 'doctor')}: {doctor['name']}\n"
        f"{get_text(language, 'working_days')}: {days}\n"
        f"{get_text(language, 'working_time')}: "
        f"{doctor['working_hours'] or not_specified}\n\n"
        f"{get_text(language, 'ask_date')}",
    )


# =====================================
# SANA TANLASH
# =====================================

@router.message(AppointmentStates.appointment_date)
async def select_appointment_date(message: Message, state: FSMContext):
    language = get_user_language(message)
    data = await state.get_data()
    chosen = data.get("day_options", {}).get(message.text)

    selected_date = (
        date.fromisoformat(chosen) if chosen
        else parse_typed_date(message.text)
    )

    if selected_date is None:
        await message.answer(get_text(language, "bad_date"))
        return

    if selected_date < datetime.now(TIMEZONE).date():
        await message.answer(get_text(language, "past_date"))
        return

    available_slots = get_selected_free_slots(
        message.bot.clinic_id, data, selected_date, selected_date
    ).get(selected_date)

    if not available_slots:
        await ask_day(
            message, state, language, get_text(language, "no_free_time")
        )
        return

    await state.update_data(
        selected_date=selected_date.isoformat(),
        available_slots=available_slots,
    )
    await state.set_state(AppointmentStates.appointment_time)

    await message.answer(
        f"{format_date(selected_date, language)}\n\n"
        f"{get_text(language, 'ask_time')}",
        reply_markup=make_keyboard(available_slots, language, columns=3),
    )


def slot_is_free(clinic_id, data, selected_time):
    selected_date = date.fromisoformat(data["selected_date"])
    free = get_selected_free_slots(
        clinic_id, data, selected_date, selected_date
    )

    return selected_time in free.get(selected_date, [])


# =====================================
# VAQT TANLASH
# =====================================

@router.message(AppointmentStates.appointment_time)
async def select_appointment_time(message: Message, state: FSMContext):
    language = get_user_language(message)
    data = await state.get_data()

    if message.text not in data.get("available_slots", []):
        await message.answer(get_text(language, "choose_from_list"))
        return

    if not slot_is_free(message.bot.clinic_id, data, message.text):
        await ask_day(
            message, state, language, get_text(language, "slot_taken")
        )
        return

    await state.update_data(selected_time=message.text)
    await state.set_state(AppointmentStates.patient_name)

    await message.answer(
        get_text(language, "ask_name"),
        reply_markup=make_keyboard([], language),
    )


# =====================================
# BEMOR ISMI
# =====================================

@router.message(AppointmentStates.patient_name)
async def enter_patient_name(message: Message, state: FSMContext):
    language = get_user_language(message)
    patient_name = (message.text or "").strip()

    if len(patient_name) < 3 or len(patient_name) > 255:
        await message.answer(get_text(language, "bad_name"))
        return

    await state.update_data(patient_name=patient_name)
    await state.set_state(AppointmentStates.patient_phone)

    await message.answer(
        get_text(language, "ask_phone"),
        reply_markup=make_phone_keyboard(language),
    )


# =====================================
# TELEFON VA TASDIQLASH OYNASI
# =====================================

@router.message(AppointmentStates.patient_phone)
async def enter_patient_phone(message: Message, state: FSMContext):
    language = get_user_language(message)

    # Raqamni yozish ham, kontakt qilib yuborish ham mumkin.
    patient_phone = (
        message.contact.phone_number if message.contact
        else (message.text or "").strip()
    )
    digits = "".join(
        character for character in patient_phone
        if character.isdigit()
    )

    if len(digits) < 9 or len(digits) > 15:
        await message.answer(get_text(language, "bad_phone"))
        return

    await state.update_data(patient_phone=patient_phone)
    await state.set_state(AppointmentStates.confirmation)

    data = await state.get_data()

    await message.answer(
        f"{get_text(language, 'check_booking')}\n\n"
        f"{booking_summary(data, language)}\n"
        f"{get_text(language, 'press_confirm')}",
        reply_markup=make_confirmation_keyboard(language),
    )


# =====================================
# QABULNI TASDIQLASH VA BAZAGA SAQLASH
# =====================================

@router.message(
    AppointmentStates.confirmation, get_text_filter("booking_confirm")
)
async def confirm_appointment(message: Message, state: FSMContext):
    clinic_id = message.bot.clinic_id
    language = get_user_language(message)
    data = await state.get_data()

    # Klinika shu orada qabulni o'chirib qo'ygan bo'lishi mumkin.
    if not appointments_enabled(clinic_id):
        await leave_booking(message, state, "booking_unavailable")
        return

    # Tasdiqlash paytida vaqtni yana tekshiramiz.
    if not slot_is_free(clinic_id, data, data["selected_time"]):
        await ask_day(
            message, state, language, get_text(language, "slot_taken")
        )
        return

    try:
        appointment_id, queue_number = create_appointment(
            clinic_id=clinic_id,
            doctor_id=data["selected_doctor_id"],
            patient_telegram_id=message.from_user.id,
            patient_name=data["patient_name"],
            patient_phone=data["patient_phone"],
            appointment_date=date.fromisoformat(data["selected_date"]),
            appointment_time=time.fromisoformat(data["selected_time"]),
            consultation_price=data["selected_price"],
        )

    except Exception as error:
        # PostgreSQL unique violation: vaqt yoki navbat boshqa yozilishda band.
        if getattr(error, "sqlstate", None) == "23505":
            await ask_day(
                message, state, language, get_text(language, "slot_taken")
            )
            return

        logger.exception("Qabulni saqlashda xato")
        await leave_booking(message, state, "booking_error")
        return

    await state.clear()

    response = (
        f"{get_text(language, 'booking_saved')}\n\n"
        f"{get_text(language, 'queue_number')}: {queue_number}\n"
        f"{get_text(language, 'appointment_id')}: {appointment_id}\n"
        f"{booking_summary(data, language)}\n"
        f"{get_text(language, 'booking_waiting')}"
    )
    keyboard = get_main_menu(clinic_id, language)

    if demo_payment_enabled(clinic_id):
        response += f"\n\n{get_text(language, 'demo_payment_hint')}"
        keyboard = make_after_booking_keyboard(appointment_id, language)

    await message.answer(response, reply_markup=keyboard)


@router.message(AppointmentStates.confirmation)
async def invalid_confirmation_choice(message: Message):
    language = get_user_language(message)

    await message.answer(
        get_text(language, "choose_from_list"),
        reply_markup=make_confirmation_keyboard(language),
    )


# =====================================
# DEMO TO'LOV
# =====================================

def get_button_id(text):
    """Tugma matnidagi "#12" raqami, topilmasa None."""
    match = re.search(r"#(\d{1,9})(?!\d)", text)
    return int(match.group(1)) if match else None


@router.message(get_prefix_filter("demo_payment_prefix"))
async def process_demo_payment(message: Message, state: FSMContext):
    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    if not demo_payment_enabled(clinic_id):
        return

    appointment_id = get_button_id(message.text)

    if appointment_id is None:
        await message.answer(get_text(language, "appointment_not_found"))
        return

    try:
        result = complete_demo_payment(
            appointment_id=appointment_id,
            patient_telegram_id=message.from_user.id,
            clinic_id=clinic_id,
        )
    except Exception:
        logger.exception("Demo to'lovda xato")
        await leave_booking(message, state, "demo_payment_error")
        return

    if not result.get("success"):
        await leave_booking(message, state, "demo_payment_failed")
        return

    await state.clear()

    title = (
        "demo_payment_again" if result.get("already_paid")
        else "demo_payment_done"
    )

    await message.answer(
        f"{get_text(language, title)}\n\n"
        f"{get_text(language, 'appointment_id')}: {result['appointment_id']}\n"
        f"{get_text(language, 'amount')}: "
        f"{format_money(result['amount'], language)}\n"
        f"{get_text(language, 'payment')}: {get_text(language, 'paid')}",
        reply_markup=get_main_menu(clinic_id, language),
    )


# =====================================
# BEMORNING QABULLARI
# =====================================

# Klinika yangi yozilishni o'chirib qo'ysa ham, bemor avval olgan
# qabulini ko'ra oladi va bekor qila oladi.
@router.message(get_text_filter("my_appointments"))
async def show_my_appointments(message: Message, state: FSMContext):
    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    appointments = get_patient_appointments(
        clinic_id, message.from_user.id
    )

    if not appointments:
        await leave_booking(message, state, "no_appointments")
        return

    await state.clear()

    keyboard_items = []
    response = f"{get_text(language, 'my_appointments_title')}\n\n"

    for row in appointments:
        (
            appointment_id,
            queue_number,
            doctor_name,
            specialty,
            appointment_date,
            appointment_time,
            price,
            status,
            payment_status,
        ) = row

        paid = "paid" if payment_status == "paid" else "unpaid"

        lines = (
            ("queue_number", queue_number),
            ("appointment_id", appointment_id),
            ("specialty", get_specialty_name(specialty, language)),
            ("doctor", doctor_name),
            ("result_date", format_date(appointment_date, language)),
            ("time", appointment_time.strftime("%H:%M")),
            ("status", get_text(language, f"status_{status}")),
            ("payment", get_text(language, paid)),
        )
        response += "".join(
            f"{get_text(language, key)}: {value}\n" for key, value in lines
        ) + "\n"

        # To'lanmagan qabul uchun demo to'lov tugmasi.
        if paid == "unpaid" and demo_payment_enabled(clinic_id):
            keyboard_items.append(
                f"{get_text(language, 'demo_payment_prefix')}{appointment_id}"
            )

        # Tugmadagi ID ichki identifikator; bemorga navbat raqami alohida ko'rsatiladi.
        keyboard_items.append(
            f"{get_text(language, 'booking_cancel_prefix')}{appointment_id} "
            f"({get_text(language, 'queue_word')} {queue_number})"
        )

    await state.set_state(AppointmentStates.my_appointments)
    keyboard = make_keyboard(keyboard_items, language)
    # Bu yerda "Bekor qilish" emas, "Bosh menyu" tugmasi tushunarliroq.
    keyboard.keyboard[-1] = [
        KeyboardButton(text=get_text(language, "back_main"))
    ]

    parts = split_message(response + get_text(language, "choose_to_cancel"))

    for part in parts:
        await message.answer(part, reply_markup=keyboard)


# =====================================
# BEMOR O'Z QABULINI BEKOR QILISHI
# =====================================

@router.message(
    AppointmentStates.my_appointments,
    get_prefix_filter("booking_cancel_prefix"),
)
async def cancel_saved_appointment(message: Message, state: FSMContext):
    clinic_id = message.bot.clinic_id
    language = get_user_language(message)
    appointment_id = get_button_id(message.text)

    cancelled = appointment_id and cancel_patient_appointment(
        clinic_id, appointment_id, message.from_user.id
    )

    if not cancelled:
        await leave_booking(message, state, "appointment_not_found")
        return

    await state.clear()
    await message.answer(
        get_text(language, "appointment_cancelled").format(queue=cancelled[1]),
        reply_markup=get_main_menu(clinic_id, language),
    )


@router.message(AppointmentStates.my_appointments)
async def invalid_my_appointments_choice(message: Message):
    await message.answer(
        get_text(get_user_language(message), "choose_from_list")
    )
