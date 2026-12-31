import logging
from aiogram import Router, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)
from decimal import Decimal

from keyboards import get_main_menu
from repositories.diagnostics_repository import get_all_diagnostics

from services.translation_service import (
    get_text,
    get_text_filter,
    get_user_language,
    LOCALES,
)

logger = logging.getLogger(__name__)

router = Router()


# =====================================
# TARJIMA YORDAMCHISI
# =====================================

def tr(language, key, fallback):
    return get_text(language, key, fallback)


def localized_values(key, fallback_values):
    values = {
        locale.TEXTS[key]
        for locale in LOCALES.values()
        if key in locale.TEXTS
    }

    values.update(fallback_values)
    return values


# =====================================
# BAZADAN DIAGNOSTIKA MA'LUMOTLARINI OLISH
# =====================================

def load_diagnostics(clinic_id):
    columns, rows = get_all_diagnostics(clinic_id)

    return [
        dict(zip(columns, row))
        for row in rows
    ]


# =====================================
# DIAGNOSTIKA MENYUSINI YARATISH
# =====================================

def create_diagnostics_menu(diagnostics, language="uz"):
    keyboard = []
    row = []

    for item in diagnostics:
        diagnostic_id = item["id"]
        name = item["name"]

        # Xizmat nomi bazadan qanday kiritilgan bo'lsa,
        # shunday ko'rsatiladi.
        button_text = f"🩻 {diagnostic_id} | {name}"

        row.append(KeyboardButton(text=button_text))

        if len(row) == 2:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    keyboard.append([
        KeyboardButton(
            text=tr(language, "back_main", "⬅️ Bosh menyu")
        )
    ])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder=tr(
            language,
            "choose_item",
            "Diagnostika xizmatini tanlang..."
        )
    )


# =====================================
# DIAGNOSTIKA BO'LIMINI OCHISH
# =====================================

@router.message(get_text_filter("diagnostics"))
async def diagnostics_handler(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    if clinic_id is None:
        await message.answer(
            tr(language, "clinic_not_found",
               "Klinika ma'lumotlarini aniqlab bo'lmadi.")
        )
        return

    try:
        diagnostics = load_diagnostics(clinic_id)

    except Exception:
        logger.exception("Diagnostika ma'lumotlarini olish xatosi")

        await message.answer(
            tr(
                language,
                "load_error",
                "Diagnostika ma'lumotlarini olishda xatolik yuz berdi."
            )
        )
        return

    if not diagnostics:
        await message.answer(
            tr(
                language,
                "section_empty",
                "Hozircha ushbu klinikada diagnostika xizmatlari mavjud emas."
            ),
            reply_markup=create_diagnostics_menu([], language)
        )
        return

    title = tr(
        language,
        "diagnostics",
        "🔬 DIAGNOSTIKA BO'LIMI"
    )

    prompt = tr(
        language,
        "choose_item",
        "Kerakli tekshiruv xizmatini tanlang:"
    )

    await message.answer(
        f"{title}\n\n{prompt}",
        reply_markup=create_diagnostics_menu(
            diagnostics,
            language
        )
    )


# =====================================
# TANLANGAN DIAGNOSTIKA HAQIDA MA'LUMOT
# =====================================

@router.message(F.text.startswith("🩻 "))
async def diagnostic_detail_handler(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    if clinic_id is None:
        await message.answer(
            tr(language, "clinic_not_found",
               "Klinika ma'lumotlarini aniqlab bo'lmadi.")
        )
        return

    try:
        button_parts = message.text.split("|", 1)

        diagnostic_id = int(
            button_parts[0].replace("🩻", "").strip()
        )

        diagnostics = load_diagnostics(clinic_id)

        item = next(
            (
                diagnostic
                for diagnostic in diagnostics
                if diagnostic["id"] == diagnostic_id
            ),
            None
        )

        if item is None:
            await message.answer(
                tr(
                    language,
                    "item_not_found",
                    "Bu diagnostika xizmati topilmadi yoki o'chirilgan."
                ),
                reply_markup=create_diagnostics_menu(
                    diagnostics,
                    language
                )
            )
            return

        # Klinikaga tegishli ma'lumotlar tarjima qilinmaydi.
        name = item.get("name") or tr(language, "not_specified", "Ko'rsatilmagan")
        category = item.get("category") or tr(language, "not_specified", "Ko'rsatilmagan")
        description = item.get("description") or tr(language, "no_info", "Ma'lumot kiritilmagan")
        preparation = item.get("preparation") or tr(language, "no_info", "Ma'lumot kiritilmagan")

        price = item.get("price")

        if price is not None:
            try:
                price_value = f"{Decimal(str(price)):,.2f}"
                price_value = price_value.rstrip("0").rstrip(".")
                price_value = price_value.replace(",", " ")
                price_text = f"{price_value} {tr(language, 'currency', '')}"
            except Exception:
                price_text = f"{price} {tr(language, 'currency', '')}"
        else:
            price_text = tr(language, "not_specified", "Ko'rsatilmagan")

        category_label = tr(language, "category", "Kategoriya")
        description_label = tr(language, "description", "Tavsif")
        preparation_label = tr(language, "preparation", "Tayyorlanish")
        price_label = tr(language, "price", "Narxi")

        response = (
            f"🔬 {name}\n\n"
            f"⚕️ {category_label}: {category}\n\n"
            f"📌 {description_label}:\n{description}\n\n"
            f"📋 {preparation_label}:\n{preparation}\n\n"
            f"💰 {price_label}: {price_text}"
        )

        await message.answer(
            response,
            reply_markup=create_diagnostics_menu(
                diagnostics,
                language
            )
        )

    except Exception:
        logger.exception("Diagnostika ma'lumotini chiqarish xatosi")

        await message.answer(
            tr(
                language,
                "load_error",
                "Diagnostika ma'lumotini chiqarishda xatolik yuz berdi."
            )
        )


# =====================================
# BOSH MENYUGA QAYTISH
# =====================================

@router.message(get_text_filter("back_main"))
async def diagnostics_back_to_main(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    clinic_menu = get_main_menu(clinic_id, language)

    main_menu_text = tr(
        language,
        "main_menu",
        "Bosh menyuga qaytdingiz."
    )

    select_prompt = tr(
        language,
        "select_section",
        "Kerakli bo'limni tanlang:"
    )

    await message.answer(
        f"{main_menu_text}\n{select_prompt}",
        reply_markup=clinic_menu
    )
