
from aiogram import Router, F
from aiogram.types import Message

from services.language_service import (
    set_language,
    get_language,
)

from keyboards import get_main_menu

from locales import uz, uz_cyrl, ru


router = Router()


LANGUAGES = {
    "🇺🇿 O‘zbekcha": "uz",
    "🇺🇿 Ўзбекча": "uz_cyrl",
    "🇷🇺 Русский": "ru",
}

LOCALES = {
    "uz": uz,
    "uz_cyrl": uz_cyrl,
    "ru": ru,
}

LANGUAGE_BUTTONS = {
    uz.TEXTS["language"],
    uz_cyrl.TEXTS["language"],
    ru.TEXTS["language"],
}


# =====================================
# TIL TANLASH KLAVIATURASI
# =====================================

def get_language_keyboard():

    from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🇺🇿 O‘zbekcha"),
                KeyboardButton(text="🇺🇿 Ўзбекча"),
            ],
            [
                KeyboardButton(text="🇷🇺 Русский"),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


# =====================================
# TIL TANLASH OYNASI
# =====================================

async def show_language_selection(message: Message):

    await message.answer(
        "🌐 Tilni tanlang / Выберите язык:",
        reply_markup=get_language_keyboard()
    )


# =====================================
# TILNI O'ZGARTIRISH TUGMASI
# =====================================

@router.message(F.text.in_(LANGUAGE_BUTTONS))
async def change_language(message: Message):

    await show_language_selection(message)


# =====================================
# TANLANGAN TILNI SAQLASH
# =====================================

@router.message(F.text.in_(LANGUAGES.keys()))
async def select_language(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)
    telegram_id = message.from_user.id

    if clinic_id is None:
        await message.answer(
            "Klinika aniqlanmadi. / Клиника не определена."
        )
        return

    language = LANGUAGES[message.text]
    locale = LOCALES[language]
    texts = locale.TEXTS

    try:
        set_language(
            clinic_id,
            telegram_id,
            language
        )

        clinic_menu = get_main_menu(
            clinic_id,
            language
        )

        await message.answer(
            f"{texts['language_changed']}\n\n"
            f"{texts['select_section']}",
            reply_markup=clinic_menu
        )

    except Exception:
        import logging

        logging.exception(
            "Bemor tilini saqlashda xatolik"
        )

        await message.answer(
            texts["language_error"]
        )
