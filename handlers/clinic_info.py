from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from keyboards import get_main_menu
from repositories.clinic_repository import get_clinic_by_id

router = Router()

# Demo klinika ID
CLINIC_ID = 1


def get_clinic_data():
    """Klinika ma'lumotlarini PostgreSQL'dan olish."""
    clinic = get_clinic_by_id(CLINIC_ID)

    if clinic:
        return clinic

    return (
        "PREMIUM MEDICAL",
        "+998 00 000 00 00",
        "Demo manzil, Toshkent shahri",
        "Dushanba–Shanba"
    )

clinic_menu = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="📍 Manzil"),
            KeyboardButton(text="🕒 Ish vaqti")
        ],
        [
            KeyboardButton(text="📞 Aloqa"),
            KeyboardButton(text="🩺 Bizning xizmatlar")
        ],
        [
            KeyboardButton(text="⬅️ Bosh menyu")
        ]
    ],
    resize_keyboard=True
)


@router.message(F.text == "📍 Klinika haqida")
async def clinic_info(message: Message):
    clinic = get_clinic_data()

    name = clinic[1]
    phone = clinic[2]
    address = clinic[3]
    working_hours = clinic[4]

    await message.answer(
        f"🏥 {name}\n\n"
        "Zamonaviy tibbiy xizmatlar ko‘rsatishga "
        "mo‘ljallangan klinika.\n\n"
        "👨‍⚕️ Malakali mutaxassislar\n"
        "🔬 Zamonaviy diagnostika\n"
        "🧪 Laboratoriya tahlillari\n"
        "💊 Davolash va muolajalar\n"
        "🏥 Jarrohlik xizmatlari\n\n"
        f"📍 Manzil: {address}\n"
        f"📞 Telefon: {phone}\n"
        f"🕒 Ish vaqti: {working_hours}\n\n"
        "Kerakli bo‘limni tanlang:",
        reply_markup=clinic_menu
    )




@router.message(F.text == "📍 Manzil")
async def clinic_address(message: Message):
    clinic = get_clinic_data()

    address = clinic[3]

    await message.answer(
        "📍 KLINIKA MANZILI\n\n"
        f"{address}"
    )


@router.message(F.text == "🕒 Ish vaqti")
async def clinic_working_hours(message: Message):
    clinic = get_clinic_data()

    working_hours = clinic[4]

    await message.answer(
        "🕒 ISH VAQTI\n\n"
        f"{working_hours}"
    )


@router.message(F.text == "📞 Aloqa")
async def clinic_contact(message: Message):
    clinic = get_clinic_data()

    name = clinic[1]
    phone = clinic[2]

    await message.answer(
        f"📞 {name} — ALOQA\n\n"
        f"Telefon: {phone}"
    )


@router.message(F.text == "🩺 Bizning xizmatlar")
async def clinic_services(message: Message):
    await message.answer(
        "🩺 BIZNING XIZMATLAR\n\n"
        "👨‍⚕️ Shifokorlar qabuli\n"
        "🔬 Diagnostika\n"
        "🧪 Laboratoriya tahlillari\n"
        "💊 Davolash va muolajalar\n"
        "🏥 Jarrohlik amaliyotlari\n\n"
        "Batafsil ma’lumot olish uchun "
        "bosh menyudagi tegishli bo‘limni tanlang."
    )

@router.message(F.text == "⬅️ Bosh menyu")
async def back_to_main(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)
    clinic_menu = get_main_menu(clinic_id)

    await message.answer(
        "🏠 Bosh menyu:",
        reply_markup=clinic_menu
    )

