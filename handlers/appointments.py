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
from repositories.appointment_repository import STATUS_LABELS, create_appointment
from repositories.payment_repository import complete_demo_payment
from services.features import appointments_enabled

logger = logging.getLogger(__name__)

router = Router()

APPOINTMENT_BUTTON = "📅 Qabulga yozilish"
MY_APPOINTMENTS_BUTTON = "📋 Mening qabullarim"
BACK_BUTTON = "⬅️ Bekor qilish"
CONFIRM_BUTTON = "✅ Tasdiqlash"
CANCEL_DRAFT_BUTTON = "❌ Yozilishni bekor qilish"
DEMO_PAYMENT_PREFIX = "💳 Demo to'lov #"

TIME_SLOT_MINUTES = 30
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

def make_keyboard(items, columns=2, include_back=True):
    keyboard = []

    for index in range(0, len(items), columns):
        keyboard.append([
            KeyboardButton(text=item)
            for item in items[index:index + columns]
        ])

    if include_back:
        keyboard.append([KeyboardButton(text=BACK_BUTTON)])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
    )


def make_confirmation_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=CONFIRM_BUTTON)],
            [KeyboardButton(text=CANCEL_DRAFT_BUTTON)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )

def make_after_booking_keyboard(appointment_id):
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=f"{DEMO_PAYMENT_PREFIX}{appointment_id}")],
            [KeyboardButton(text=MY_APPOINTMENTS_BUTTON)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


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


def get_booked_times(clinic_id, doctor_id, appointment_date):
    query = """
        SELECT appointment_time
        FROM appointments
        WHERE clinic_id = %s
          AND doctor_id = %s
          AND appointment_date = %s
          AND status <> 'cancelled'
    """

    rows = fetch_all(
        query,
        (clinic_id, doctor_id, appointment_date),
    )

    return {
        row[0].strftime("%H:%M")
        for row in rows
    }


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
        JOIN doctors AS d ON d.id = a.doctor_id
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


def format_price(price):
    return f"{price:,.0f}".replace(",", " ")


# =====================================
# ORQAGA / JORIY YOZILISHNI BEKOR QILISH
# =====================================

@router.message(F.text == BACK_BUTTON)
async def cancel_appointment_flow(message: Message, state: FSMContext):
    await state.clear()

    from keyboards import get_main_menu

    clinic_id = getattr(message.bot, "clinic_id", None)
    await message.answer(
        "Joriy yozilish jarayoni bekor qilindi.",
        reply_markup=get_main_menu(clinic_id, "uz"),
    )


@router.message(F.text == CANCEL_DRAFT_BUTTON)
async def cancel_draft(message: Message, state: FSMContext):
    await state.clear()

    from keyboards import get_main_menu

    await message.answer(
        "Yozilish tasdiqlanmadi va saqlanmadi.",
        reply_markup=get_main_menu(message.bot.clinic_id, "uz"),
    )


# =====================================
# QABULGA YOZILISHNI BOSHLASH
# =====================================

@router.message(F.text == APPOINTMENT_BUTTON)
async def start_appointment(message: Message, state: FSMContext):
    clinic_id = getattr(message.bot, "clinic_id", None)

    if not appointments_enabled(clinic_id):
        return

    columns, rows = get_doctors_by_clinic(clinic_id)
    doctors = [dict(zip(columns, row)) for row in rows]

    specialties = list(dict.fromkeys(
        doctor["specialty"] for doctor in doctors
    ))

    if not specialties:
        await message.answer(
            "Hozircha shifokorlar ro'yxati mavjud emas."
        )
        return

    await state.clear()
    await state.update_data(available_specialties=specialties)
    await state.set_state(AppointmentStates.specialty)

    await message.answer(
        "Qaysi mutaxassislik bo'yicha qabulga yozilmoqchisiz?",
        reply_markup=make_keyboard(specialties),
    )


# =====================================
# MUTAXASSISLIK TANLASH
# =====================================

@router.message(AppointmentStates.specialty)
async def select_specialty(message: Message, state: FSMContext):
    data = await state.get_data()
    specialties = data.get("available_specialties", [])

    if message.text not in specialties:
        await message.answer(
            "Iltimos, ro'yxatdan mutaxassislikni tanlang."
        )
        return

    columns, rows = get_doctors_by_specialty(
        message.text, message.bot.clinic_id
    )
    doctors = [dict(zip(columns, row)) for row in rows]

    if not doctors:
        await message.answer(
            "Bu yo'nalishda hozircha shifokor mavjud emas."
        )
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
        selected_specialty=message.text,
        available_doctors=available_doctors,
    )
    await state.set_state(AppointmentStates.doctor)

    await message.answer(
        "Kerakli shifokorni tanlang:",
        reply_markup=make_keyboard([
            doctor["name"] for doctor in available_doctors
        ]),
    )


# =====================================
# SHIFOKOR TANLASH
# =====================================

@router.message(AppointmentStates.doctor)
async def select_doctor(message: Message, state: FSMContext):
    data = await state.get_data()
    doctors = data.get("available_doctors", [])

    selected_doctor = next(
        (doctor for doctor in doctors if doctor["name"] == message.text),
        None,
    )

    if not selected_doctor:
        await message.answer(
            "Iltimos, ro'yxatdan shifokorni tanlang."
        )
        return

    await state.update_data(
        selected_doctor_id=selected_doctor["id"],
        selected_doctor_name=selected_doctor["name"],
        selected_working_days=selected_doctor["working_days"],
        selected_working_hours=selected_doctor["working_hours"],
        selected_price=selected_doctor["consultation_price"],
    )
    await state.set_state(AppointmentStates.appointment_date)

    await message.answer(
        f"Shifokor: {selected_doctor['name']}\n"
        f"Ish kunlari: {selected_doctor['working_days']}\n"
        f"Ish vaqti: {selected_doctor['working_hours']}\n\n"
        "Qabul sanasini kiriting.\n"
        "Masalan: 2026-12-10",
        reply_markup=make_keyboard([]),
    )


# =====================================
# SANA TANLASH
# =====================================

@router.message(AppointmentStates.appointment_date)
async def select_appointment_date(message: Message, state: FSMContext):
    try:
        selected_date = datetime.strptime(
            (message.text or "").strip(), "%Y-%m-%d"
        ).date()
    except ValueError:
        await message.answer(
            "Sanani YYYY-MM-DD formatida kiriting.\n"
            "Masalan: 2026-12-10"
        )
        return

    today = datetime.now(TIMEZONE).date()

    if selected_date < today:
        await message.answer(
            "O'tgan sanaga qabulga yozilish mumkin emas."
        )
        return

    data = await state.get_data()
    working_days = get_working_weekdays(data["selected_working_days"])

    if selected_date.weekday() not in working_days:
        await message.answer(
            "Tanlangan kuni shifokor ishlamaydi.\n"
            f"Ish kunlari: {data['selected_working_days']}"
        )
        return

    all_slots = generate_time_slots(data["selected_working_hours"])
    booked_slots = get_booked_times(
        message.bot.clinic_id, data["selected_doctor_id"], selected_date
    )

    available_slots = [
        slot for slot in all_slots if slot not in booked_slots
    ]

    if selected_date == today:
        current_time = datetime.now(TIMEZONE).time()
        available_slots = [
            slot for slot in available_slots
            if datetime.strptime(slot, "%H:%M").time() > current_time
        ]

    if not available_slots:
        await message.answer(
            "Bu sanada bo'sh vaqt qolmagan.\n"
            "Boshqa sanani kiriting."
        )
        return

    await state.update_data(
        selected_date=selected_date.isoformat(),
        available_slots=available_slots,
    )
    await state.set_state(AppointmentStates.appointment_time)

    await message.answer(
        "Bo'sh vaqtni tanlang:",
        reply_markup=make_keyboard(available_slots),
    )


# =====================================
# VAQT TANLASH
# =====================================

@router.message(AppointmentStates.appointment_time)
async def select_appointment_time(message: Message, state: FSMContext):
    data = await state.get_data()
    available_slots = data.get("available_slots", [])

    if message.text not in available_slots:
        await message.answer(
            "Iltimos, ro'yxatdan bo'sh vaqtni tanlang."
        )
        return

    appointment_date = date.fromisoformat(data["selected_date"])
    booked_slots = get_booked_times(
        message.bot.clinic_id, data["selected_doctor_id"], appointment_date
    )

    if message.text in booked_slots:
        await message.answer(
            "Kechirasiz, bu vaqt hozirgina band qilindi. "
            "Boshqa sanani tanlash uchun sanani qayta kiriting."
        )
        await state.set_state(AppointmentStates.appointment_date)
        return

    await state.update_data(selected_time=message.text)
    await state.set_state(AppointmentStates.patient_name)

    await message.answer(
        "Iltimos, ism-familiyangizni kiriting:"
    )


# =====================================
# BEMOR ISMI
# =====================================

@router.message(AppointmentStates.patient_name)
async def enter_patient_name(message: Message, state: FSMContext):
    patient_name = (message.text or "").strip()

    if len(patient_name) < 3 or len(patient_name) > 255:
        await message.answer(
            "Ism-familiyangizni to'g'ri kiriting."
        )
        return

    await state.update_data(patient_name=patient_name)
    await state.set_state(AppointmentStates.patient_phone)

    await message.answer(
        "Telefon raqamingizni kiriting.\n"
        "Masalan: +998901234567"
    )


# =====================================
# TELEFON VA TASDIQLASH OYNASI
# =====================================

@router.message(AppointmentStates.patient_phone)
async def enter_patient_phone(message: Message, state: FSMContext):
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
        await message.answer(
            "Telefon raqamini to'g'ri kiriting.\n"
            "Masalan: +998901234567"
        )
        return

    await state.update_data(patient_phone=patient_phone)
    await state.set_state(AppointmentStates.confirmation)

    data = await state.get_data()

    await message.answer(
        "📋 QABUL MA'LUMOTLARINI TEKSHIRING\n\n"
        f"Mutaxassislik: {data['selected_specialty']}\n"
        f"Shifokor: {data['selected_doctor_name']}\n"
        f"Sana: {data['selected_date']}\n"
        f"Vaqt: {data['selected_time']}\n"
        f"Ism-familiya: {data['patient_name']}\n"
        f"Telefon: {patient_phone}\n"
        f"Qabul narxi: {format_price(data['selected_price'])} so'm\n\n"
        "Ma'lumotlar to'g'ri bo'lsa, «Tasdiqlash» tugmasini bosing.",
        reply_markup=make_confirmation_keyboard(),
    )


# =====================================
# QABULNI TASDIQLASH VA BAZAGA SAQLASH
# =====================================

@router.message(AppointmentStates.confirmation, F.text == CONFIRM_BUTTON)
async def confirm_appointment(message: Message, state: FSMContext):
    data = await state.get_data()

    appointment_date = date.fromisoformat(data["selected_date"])
    appointment_time = time.fromisoformat(data["selected_time"])

    # Tasdiqlash paytida vaqtni yana tekshiramiz.
    booked_slots = get_booked_times(
        message.bot.clinic_id, data["selected_doctor_id"], appointment_date
    )

    if data["selected_time"] in booked_slots:
        await state.clear()
        await message.answer(
            "Kechirasiz, tanlangan vaqt hozirgina band qilindi. "
            "Iltimos, qaytadan qabul vaqtini tanlang."
        )
        return

    try:
        appointment_id, queue_number = create_appointment(
            clinic_id=message.bot.clinic_id,
            doctor_id=data["selected_doctor_id"],
            patient_telegram_id=message.from_user.id,
            patient_name=data["patient_name"],
            patient_phone=data["patient_phone"],
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            consultation_price=data["selected_price"],
        )

    except Exception as error:
        # PostgreSQL unique violation: vaqt yoki navbat boshqa yozilishda band.
        if getattr(error, "sqlstate", None) == "23505":
            await state.clear()
            await message.answer(
                "Kechirasiz, bu vaqt boshqa bemor tomonidan band qilindi. "
                "Iltimos, yangi vaqt tanlab qayta yoziling."
            )
            return

        logger.exception("Qabulni saqlashda xato")
        await state.clear()
        await message.answer(
            "Qabulni saqlashda xatolik yuz berdi. "
            "Iltimos, keyinroq urinib ko'ring."
        )
        return

    await state.clear()

    from keyboards import get_main_menu

    await message.answer(
        "✅ Qabulga yozilish so'rovingiz qabul qilindi!\n\n"
        f"Navbat raqami: {queue_number}\n"
        f"Qabul ID: {appointment_id}\n"
        f"Mutaxassislik: {data['selected_specialty']}\n"
        f"Shifokor: {data['selected_doctor_name']}\n"
        f"Sana: {data['selected_date']}\n"
        f"Vaqt: {data['selected_time']}\n"
        f"Ism-familiya: {data['patient_name']}\n"
        f"Telefon: {data['patient_phone']}\n"
        f"Qabul narxi: {format_price(data['selected_price'])} so'm\n\n"
        "Holati: klinika tasdig'ini kutmoqda.\n"
        "To'lov: amalga oshirilmagan.\n\n"
        "Demo to'lovni amalga oshirish uchun quyidagi tugmani bosing. "
        "Haqiqiy pul yechilmaydi.",
        reply_markup=make_after_booking_keyboard(appointment_id),
    )


@router.message(AppointmentStates.confirmation, F.text)
async def invalid_confirmation_choice(message: Message):
    await message.answer(
        "Iltimos, «Tasdiqlash» yoki «Yozilishni bekor qilish» tugmasini bosing.",
        reply_markup=make_confirmation_keyboard(),
    )


# =====================================
# DEMO TO'LOV
# =====================================

@router.message(F.text.startswith(DEMO_PAYMENT_PREFIX))
async def process_demo_payment(message: Message, state: FSMContext):
    clinic_id = getattr(message.bot, "clinic_id", None)

    if not appointments_enabled(clinic_id):
        return

    try:
        appointment_id = int(message.text.split("#", 1)[1].strip())
    except (ValueError, IndexError):
        await message.answer("Qabul raqami noto'g'ri.")
        return

    await state.clear()

    try:
        result = complete_demo_payment(
            appointment_id=appointment_id,
            patient_telegram_id=message.from_user.id,
            clinic_id=clinic_id,
        )
    except Exception:
        logger.exception("Demo to'lovda xato")
        from keyboards import get_main_menu
        await message.answer(
            "Demo to'lovni amalga oshirishda xatolik yuz berdi. "
            "Iltimos, keyinroq urinib ko'ring.",
            reply_markup=get_main_menu(message.bot.clinic_id, "uz"),
        )
        return

    from keyboards import get_main_menu

    if not result.get("success"):
        await message.answer(
            result.get("message", "To'lov amalga oshmadi."),
            reply_markup=get_main_menu(message.bot.clinic_id, "uz"),
        )
        return

    amount_text = format_price(result["amount"])

    if result.get("already_paid"):
        await message.answer(
            "✅ Bu qabul uchun demo to'lov avval amalga oshirilgan.\n\n"
            f"Qabul ID: {result['appointment_id']}\n"
            f"To'lov summasi: {amount_text} so'm\n"
            "To'lov holati: PAID",
            reply_markup=get_main_menu(message.bot.clinic_id, "uz"),
        )
        return

    await message.answer(
        "🎉 DEMO TO'LOV MUVAFFAQIYATLI!\n\n"
        f"To'lov raqami: {result['payment_id']}\n"
        f"Qabul ID: {result['appointment_id']}\n"
        f"To'lov summasi: {amount_text} so'm\n"
        f"Tranzaksiya: {result['transaction_id']}\n"
        "To'lov holati: PAID\n\n"
        "Eslatma: bu demo to'lov, haqiqiy pul yechilmadi. "
        "Qabul klinika tasdig'ini kutmoqda.",
        reply_markup=get_main_menu(message.bot.clinic_id, "uz"),
    )


# =====================================
# BEMORNING QABULLARI
# =====================================

@router.message(F.text == MY_APPOINTMENTS_BUTTON)
async def show_my_appointments(message: Message, state: FSMContext):
    clinic_id = getattr(message.bot, "clinic_id", None)

    if not appointments_enabled(clinic_id):
        return

    await state.clear()

    appointments = get_patient_appointments(
        clinic_id, message.from_user.id
    )

    if not appointments:
        await message.answer(
            "Sizda hozircha faol qabullar mavjud emas."
        )
        return

    keyboard_items = []
    response = "📋 SIZNING FAOL QABULLARINGIZ\n\n"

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

        time_text = appointment_time.strftime("%H:%M")
        date_text = appointment_date.strftime("%Y-%m-%d")

        response += (
            f"Navbat raqami: {queue_number}\n"
            f"Qabul ID: {appointment_id}\n"
            f"Mutaxassislik: {specialty}\n"
            f"Shifokor: {doctor_name}\n"
            f"Sana: {date_text}\n"
            f"Vaqt: {time_text}\n"
            f"Holati: {STATUS_LABELS.get(status, status)}\n"
            f"To'lov: {'to‘langan' if payment_status == 'paid' else 'to‘lanmagan'}\n\n"
        )

        # To'lanmagan qabul uchun demo to'lov tugmasi.
        if payment_status != "paid":
            keyboard_items.append(f"{DEMO_PAYMENT_PREFIX}{appointment_id}")

        # Tugmadagi ID ichki identifikator; bemorga navbat raqami alohida ko'rsatiladi.
        keyboard_items.append(
            f"❌ Bekor qilish #{appointment_id} (navbat {queue_number})"
        )

    await state.set_state(AppointmentStates.my_appointments)
    await message.answer(
        response + "Bekor qilmoqchi bo'lgan qabulingizni tanlang:",
        reply_markup=make_keyboard(keyboard_items),
    )


# =====================================
# BEMOR O'Z QABULINI BEKOR QILISHI
# =====================================

@router.message(
    AppointmentStates.my_appointments,
    F.text.startswith("❌ Bekor qilish #"),
)
async def cancel_saved_appointment(
    message: Message,
    state: FSMContext,
):
    try:
        button_value = message.text.split("#", 1)[1]
        appointment_id = int(button_value.split()[0])
    except (ValueError, IndexError):
        await message.answer("Qabul raqami noto'g'ri.")
        return

    cancelled_appointment = cancel_patient_appointment(
        message.bot.clinic_id,
        appointment_id,
        message.from_user.id,
    )

    if cancelled_appointment is None:
        await message.answer(
            "Qabul topilmadi yoki u avval bekor qilingan."
        )
        await state.clear()
        return

    cancelled_id, cancelled_queue_number = cancelled_appointment
    await state.clear()

    from keyboards import get_main_menu

    await message.answer(
        f"✅ {cancelled_queue_number}-navbatdagi qabulingiz bekor qilindi.\n"
        f"Qabul ID: {cancelled_id}\n"
        "Ushbu vaqt yana boshqa bemorlar uchun bo'shatildi.",
        reply_markup=get_main_menu(message.bot.clinic_id, "uz"),
    )


@router.message(AppointmentStates.my_appointments)
async def invalid_my_appointments_choice(message: Message):
    await message.answer(
        "Iltimos, bekor qilmoqchi bo'lgan qabulingiz tugmasini tanlang."
    )
