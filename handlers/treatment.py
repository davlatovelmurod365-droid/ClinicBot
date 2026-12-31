
from decimal import Decimal

from aiogram import Router, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)

from keyboards import get_main_menu
from repositories.treatment_repository import get_all_treatment

from services.translation_service import (
    get_text,
    get_text_filter,
    get_user_language,
)

router = Router()


# =====================================
# TARJIMA YORDAMCHISI
# =====================================

def tr(language, key, fallback):
    return get_text(language, key, fallback)


# =====================================
# BAZADAN MUOLAJALARNI OLISH
# =====================================

def load_treatment(clinic_id):
    if clinic_id is None:
        return []

    columns, rows = get_all_treatment(clinic_id)

    return [
        dict(zip(columns, row))
        for row in rows
    ]


# =====================================
# NARXNI FORMATLASH
# =====================================

def format_price(price, language="uz"):
    if price is None:
        return tr(language, "not_specified", "Ko'rsatilmagan")

    try:
        value = Decimal(str(price))
        formatted = f"{value:,.2f}"
        formatted = formatted.rstrip("0").rstrip(".")
        formatted = formatted.replace(",", " ")

        currency = {
            "uz": "so'm",
            "uz_cyrl": "сўм",
            "ru": "сум",
        }.get(language, "so'm")

        return f"{formatted} {currency}"

    except Exception:
        return f"{price}"


# =====================================
# MUOLAJALAR MENYUSI
# =====================================

def create_treatment_menu(treatments, language="uz"):
    keyboard = []
    row = []

    for item in treatments:
        treatment_id = item["id"]
        name = item.get("name") or "Nomsiz muolaja"

        button_text = f"💊 {treatment_id} | {name}"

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
            "select_test",
            "Muolajani tanlang..."
        )
    )


# =====================================
# DAVOLASH BO'LIMINI OCHISH
# =====================================

@router.message(get_text_filter("treatment"))
async def treatment_handler(message: Message):
    language = get_user_language(message)
    clinic_id = getattr(message.bot, "clinic_id", None)

    if clinic_id is None:
        await message.answer(
            tr(
                language,
                "clinic_not_found",
                "Klinika ma'lumotlarini aniqlab bo'lmadi."
            )
        )
        return

    try:
        treatments = load_treatment(clinic_id)

        print("========== TREATMENT HANDLER ==========")
        print("BUTTON:", repr(message.text))
        print("BOT CLINIC ID:", clinic_id)
        print("TREATMENT COUNT:", len(treatments))
        print("=======================================")

    except Exception as e:
        print(f"Muolajalarni olish xatosi: {e}")

        await message.answer(
            tr(
                language,
                "language_error",
                "Muolajalar ma'lumotlarini olishda xatolik yuz berdi."
            )
        )
        return

    if not treatments:
        await message.answer(
            tr(
                language,
                "no_results",
                "Hozircha ushbu klinikada muolajalar mavjud emas."
            ),
            reply_markup=create_treatment_menu([], language)
        )
        return

    title = tr(
        language,
        "treatment",
        "💊 DAVOLASH VA MUOLAJALAR"
    )

    prompt = tr(
        language,
        "select_test",
        "Kerakli muolajani tanlang:"
    )

    await message.answer(
        f"{title}\n\n{prompt}",
        reply_markup=create_treatment_menu(
            treatments,
            language
        )
    )


# =====================================
# TANLANGAN MUOLAJANI KO'RSATISH
# =====================================

@router.message(F.text.regexp(r"^💊 \d+ \|"))
async def treatment_detail_handler(message: Message):
    language = get_user_language(message)
    clinic_id = getattr(message.bot, "clinic_id", None)

    if clinic_id is None:
        await message.answer(
            tr(
                language,
                "clinic_not_found",
                "Klinika ma'lumotlarini aniqlab bo'lmadi."
            )
        )
        return

    try:
        button_parts = message.text.split("|", 1)

        if len(button_parts) != 2:
            return

        treatment_id = int(
            button_parts[0].replace("💊", "").strip()
        )

        treatments = load_treatment(clinic_id)

        item = next(
            (
                treatment
                for treatment in treatments
                if treatment["id"] == treatment_id
            ),
            None
        )

        if item is None:
            await message.answer(
                tr(
                    language,
                    "not_specified",
                    "Bu muolaja topilmadi yoki o'chirilgan."
                ),
                reply_markup=create_treatment_menu(
                    treatments,
                    language
                )
            )
            return

        # Klinikaga tegishli ma'lumotlar tarjima qilinmaydi.
        name = item.get("name") or "Ko'rsatilmagan"
        category = item.get("category") or "Ko'rsatilmagan"
        description = item.get("description") or "Ma'lumot kiritilmagan"
        duration = item.get("duration") or "Ko'rsatilmagan"
        preparation = item.get("preparation") or "Ma'lumot kiritilmagan"

        price_text = format_price(
            item.get("price"),
            language
        )

        category_label = tr(language, "category", "Kategoriya")
        description_label = tr(language, "description", "Tavsif")
        duration_label = tr(language, "duration", "Davomiyligi")
        preparation_label = tr(
            language,
            "preparation",
            "Tayyorlanish tartibi"
        )
        price_label = tr(language, "consultation_price", "Narxi")

        response = (
            f"💊 {name}\n\n"
            f"⚕️ {category_label}: {category}\n\n"
            f"📌 {description_label}:\n{description}\n\n"
            f"⏱ {duration_label}: {duration}\n\n"
            f"📋 {preparation_label}:\n{preparation}\n\n"
            f"💰 {price_label}: {price_text}"
        )

        await message.answer(
            response,
            reply_markup=create_treatment_menu(
                treatments,
                language
            )
        )

    except Exception as e:
        print(f"Muolaja ma'lumotini chiqarish xatosi: {e}")

        await message.answer(
            tr(
                language,
                "language_error",
                "Muolaja ma'lumotini chiqarishda xatolik yuz berdi."
            )
        )


# =====================================
# BOSH MENYUGA QAYTISH
# =====================================

@router.message(get_text_filter("back_main"))
async def treatment_back_to_main(message: Message):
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
