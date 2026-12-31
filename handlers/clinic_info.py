
from aiogram import Router
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from repositories.clinic_repository import get_clinic_by_id
from services.translation_service import (
    get_text,
    get_text_filter,
    get_user_language,
    translate_days,
)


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

def get_maps_keyboard(language, google_maps_url=None, yandex_maps_url=None):

    buttons = []

    if yandex_maps_url:
        buttons.append(
            InlineKeyboardButton(
                text=get_text(language, "yandex_map"),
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

def get_clinic_menu(language):
    rows = (
        ("clinic_address", "working_hours"),
        ("contact", "clinic_services"),
        ("back_main",),
    )

    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=get_text(language, key)) for key in row]
            for row in rows
        ],
        resize_keyboard=True,
    )


def get_services_list(language):
    """Klinika bo'limlari ro'yxati, bosh menyudagi nomlar bilan bir xil."""
    return "\n".join(
        get_text(language, key)
        for key in (
            "doctors", "diagnostics", "laboratory", "treatment", "operations"
        )
    )


# =========================
# KLINIKA HAQIDA
# =========================

@router.message(get_text_filter("clinic_info"))
async def clinic_info(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)
    no_info = get_text(language, "no_info")
    clinic = get_clinic_data(clinic_id)

    if not clinic:
        await message.answer(
            no_info
        )
        return

    name = clinic[1]
    phone = clinic[2]
    address = clinic[3]
    working_hours = clinic[4]

    await message.answer(
        f"🏥 {name}\n\n"
        f"{get_text(language, 'clinic_about')}\n\n"
        f"{get_services_list(language)}\n\n"
        f"📍 {get_text(language, 'address')}: {address or no_info}\n"
        f"📞 {get_text(language, 'phone')}: {phone or no_info}\n"
        f"{get_text(language, 'working_hours')}: {translate_days(working_hours or no_info, language)}\n\n"
        f"{get_text(language, 'select_section')}",
        reply_markup=get_clinic_menu(language)
    )


# =========================
# KLINIKA MANZILI
# =========================

@router.message(get_text_filter("clinic_address"))
async def clinic_address(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)
    no_info = get_text(language, "no_info")
    clinic = get_clinic_data(clinic_id)

    if not clinic:
        await message.answer(
            no_info
        )
        return

    address = clinic[3]
    latitude = clinic[6]
    longitude = clinic[7]
    landmark = clinic[8]
    google_maps_url = clinic[9]
    yandex_maps_url = clinic[10]

    text = (
        f"{get_text(language, 'address_title')}\n\n"
        f"🏥 {clinic[1]}\n\n"
        f"{get_text(language, 'address')}: {address or no_info}\n"
    )

    if landmark:
        text += f"\n{get_text(language, 'landmark')}: {landmark}\n"

    maps_keyboard = get_maps_keyboard(
        language,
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

@router.message(get_text_filter("working_hours"))
async def clinic_working_hours(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)
    no_info = get_text(language, "no_info")
    clinic = get_clinic_data(clinic_id)

    if not clinic:
        await message.answer(
            no_info
        )
        return

    working_hours = clinic[4]

    await message.answer(
        f"{get_text(language, 'working_hours')}\n\n"
        f"{translate_days(working_hours or no_info, language)}"
    )


# =========================
# KLINIKA ALOQA
# =========================

@router.message(get_text_filter("contact"))
async def clinic_contact(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)
    no_info = get_text(language, "no_info")
    clinic = get_clinic_data(clinic_id)

    if not clinic:
        await message.answer(
            no_info
        )
        return

    name = clinic[1]
    phone = clinic[2]

    await message.answer(
        f"📞 {name}\n\n"
        f"{get_text(language, 'phone')}: {phone or no_info}"
    )


# =========================
# KLINIKA XIZMATLARI
# =========================

@router.message(get_text_filter("clinic_services"))
async def clinic_services(message: Message):

    language = get_user_language(message)

    await message.answer(
        f"{get_text(language, 'services_title')}\n\n"
        f"{get_services_list(language)}\n\n"
        f"{get_text(language, 'services_hint')}"
    )
