
from aiogram import Router, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from keyboards import get_main_menu
from repositories.clinic_repository import get_clinic_by_id


router = Router()


# =========================
# KLINIKA MA'LUMOTLARINI OLISH
# =========================

def get_clinic_data(clinic_id):
    """Klinika ma'lumotlarini PostgreSQL'dan olish."""

    if clinic_id is None:
        return None

    return get_clinic_by_id(clinic_id)


# =========================
# XARITA TUGMALARINI YARATISH
# =========================

def get_maps_keyboard(google_maps_url=None, yandex_maps_url=None):

    buttons = []

    if yandex_maps_url:
        buttons.append(
            InlineKeyboardButton(
                text="🗺 Yandex Xarita",
                url=yandex_maps_url
            )
        )

    if google_maps_url:
        buttons.append(
            InlineKeyboardButton(
                text="📍 Google Maps",
                url=google_maps_url
            )
        )

    if not buttons:
        return None

    return InlineKeyboardMarkup(
        inline_keyboard=[buttons]
    )


# =========================
# KLINIKA ICHKI MENYUSI
# =========================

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


# =========================
# KLINIKA HAQIDA
# =========================

@router.message(F.text == "📍 Klinika haqida")
async def clinic_info(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    clinic = get_clinic_data(clinic_id)

    if not clinic:
        await message.answer(
            "Klinika ma'lumotlari topilmadi."
        )
        return

    name = clinic[1]
    phone = clinic[2]
    address = clinic[3]
    working_hours = clinic[4]

    await message.answer(
        f"🏥 {name}\n\n"
        "Zamonaviy tibbiy xizmatlar ko'rsatishga "
        "mo'ljallangan klinika.\n\n"
        "👨‍⚕️ Malakali mutaxassislar\n"
        "🔬 Zamonaviy diagnostika\n"
        "🧪 Laboratoriya tahlillari\n"
        "💊 Davolash va muolajalar\n"
        "🏥 Jarrohlik xizmatlari\n\n"
        f"📍 Manzil: {address or 'Kiritilmagan'}\n"
        f"📞 Telefon: {phone or 'Kiritilmagan'}\n"
        f"🕒 Ish vaqti: {working_hours or 'Kiritilmagan'}\n\n"
        "Kerakli bo'limni tanlang:",
        reply_markup=clinic_menu
    )


# =========================
# KLINIKA MANZILI
# =========================

@router.message(F.text == "📍 Manzil")
async def clinic_address(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    clinic = get_clinic_data(clinic_id)

    if not clinic:
        await message.answer(
            "Klinika ma'lumotlari topilmadi."
        )
        return

    address = clinic[3]
    latitude = clinic[6]
    longitude = clinic[7]
    landmark = clinic[8]
    google_maps_url = clinic[9]
    yandex_maps_url = clinic[10]

    text = (
        "📍 BIZNING MANZILIMIZ\n\n"
        f"🏥 {clinic[1]}\n\n"
        f"Manzil: {address or 'Kiritilmagan'}\n"
    )

    if landmark:
        text += f"\n📌 Mo'ljal: {landmark}\n"

    text += "\nXaritadan joylashuvimizni ko'rishingiz mumkin."

    maps_keyboard = get_maps_keyboard(
        google_maps_url,
        yandex_maps_url
    )

    await message.answer(
        text,
        reply_markup=maps_keyboard
    )

    # Telegram orqali aniq lokatsiya yuborish
    if latitude is not None and longitude is not None:
        await message.answer_location(
            latitude=float(latitude),
            longitude=float(longitude)
        )


# =========================
# ISH VAQTI
# =========================

@router.message(F.text == "🕒 Ish vaqti")
async def clinic_working_hours(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    clinic = get_clinic_data(clinic_id)

    if not clinic:
        await message.answer(
            "Klinika ma'lumotlari topilmadi."
        )
        return

    working_hours = clinic[4]

    await message.answer(
        "🕒 ISH VAQTI\n\n"
        f"{working_hours or 'Ma’lumot kiritilmagan'}"
    )


# =========================
# KLINIKA ALOQA
# =========================

@router.message(F.text == "📞 Aloqa")
async def clinic_contact(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    clinic = get_clinic_data(clinic_id)

    if not clinic:
        await message.answer(
            "Klinika ma'lumotlari topilmadi."
        )
        return

    name = clinic[1]
    phone = clinic[2]

    await message.answer(
        f"📞 {name} — ALOQA\n\n"
        f"Telefon: {phone or 'Kiritilmagan'}"
    )


# =========================
# KLINIKA XIZMATLARI
# =========================

@router.message(F.text == "🩺 Bizning xizmatlar")
async def clinic_services(message: Message):

    await message.answer(
        "🩺 BIZNING XIZMATLAR\n\n"
        "👨‍⚕️ Shifokorlar qabuli\n"
        "🔬 Diagnostika\n"
        "🧪 Laboratoriya tahlillari\n"
        "💊 Davolash va muolajalar\n"
        "🏥 Jarrohlik amaliyotlari\n\n"
        "Batafsil ma'lumot olish uchun "
        "bosh menyudagi tegishli bo'limni tanlang."
    )


# =========================
# BOSH MENYUGA QAYTISH
# =========================

@router.message(F.text == "⬅️ Bosh menyu")
async def back_to_main(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    main_menu = get_main_menu(clinic_id)

    await message.answer(
        "🏠 Bosh menyu:",
        reply_markup=main_menu
    )
