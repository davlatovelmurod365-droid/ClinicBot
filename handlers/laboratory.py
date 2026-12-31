import logging
from decimal import Decimal, InvalidOperation

from aiogram import Router, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)

from keyboards import get_main_menu
from repositories.laboratory_repository import get_all_laboratory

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


def get_category_back_text(language):
    translations = {
        "uz": "⬅️ Laboratoriya kategoriyalariga qaytish",
        "uz_cyrl": "⬅️ Лаборатория категорияларига қайтиш",
        "ru": "⬅️ Вернуться к категориям лаборатории",
    }

    return translations.get(language, translations["uz"])


def get_category_back_filter():
    return F.text.in_([
        "⬅️ Laboratoriya kategoriyalariga qaytish",
        "⬅️ Лаборатория категорияларига қайтиш",
        "⬅️ Вернуться к категориям лаборатории",
    ])


# =====================================
# NARXNI FORMATLASH
# =====================================

def format_price(price, language="uz"):
    if price is None:
        return tr(language, "not_specified", "Narx belgilanmagan")

    try:
        amount = Decimal(str(price))
        formatted = f"{amount:,.2f}".rstrip("0").rstrip(".")
        formatted = formatted.replace(",", " ")

        return f"{formatted} {tr(language, 'currency', '')}"

    except (InvalidOperation, ValueError, TypeError):
        return f"{price} {tr(language, 'currency', '')}"


# =====================================
# BAZADAN LABORATORIYA MA'LUMOTLARINI OLISH
# =====================================

def load_laboratory(clinic_id):
    if clinic_id is None:
        return []

    columns, rows = get_all_laboratory(clinic_id)

    if not rows:
        return []

    return [
        dict(zip(columns, row))
        for row in rows
    ]


# =====================================
# KATEGORIYALARNI ANIQLASH
# =====================================

def get_categories(laboratory):
    return sorted({
        (item.get("category") or "Boshqa tahlillar").strip()
        for item in laboratory
    })


# =====================================
# KATEGORIYALAR MENYUSI
# =====================================

def create_category_menu(laboratory, language="uz"):
    categories = get_categories(laboratory)

    keyboard = []

    for index in range(0, len(categories), 2):
        row = [
            KeyboardButton(text=f"🧫 {category}")
            for category in categories[index:index + 2]
        ]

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
            "Tahlil kategoriyasini tanlang..."
        )
    )


# =====================================
# TAHLILLAR MENYUSI
# =====================================

def create_analysis_menu(analyses, language="uz"):
    keyboard = []

    for index in range(0, len(analyses), 2):
        row = []

        for item in analyses[index:index + 2]:
            button_text = f"🧪 {item['id']} | {item['name']}"
            row.append(KeyboardButton(text=button_text))

        keyboard.append(row)

    keyboard.append([
        KeyboardButton(
            text=get_category_back_text(language)
        )
    ])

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
            "Kerakli tahlilni tanlang..."
        )
    )


# =====================================
# LABORATORIYA BO'LIMINI OCHISH
# =====================================

@router.message(get_text_filter("laboratory"))
async def laboratory_handler(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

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
        laboratory = load_laboratory(clinic_id)

    except Exception:
        logger.exception("Laboratoriya ma'lumotlarini olish xatosi")

        await message.answer(
            tr(
                language,
                "load_error",
                "Laboratoriya ma'lumotlarini olishda xatolik yuz berdi."
            )
        )
        return

    if not laboratory:
        await message.answer(
            tr(
                language,
                "section_empty",
                "Hozircha laboratoriya tahlillari mavjud emas."
            ),
            reply_markup=create_category_menu([], language)
        )
        return

    title = tr(
        language,
        "laboratory",
        "🧪 LABORATORIYA BO'LIMI"
    )

    prompt = tr(
        language,
        "choose_item",
        "Kerakli tahlil kategoriyasini tanlang:"
    )

    await message.answer(
        f"{title}\n\n{prompt}",
        reply_markup=create_category_menu(
            laboratory,
            language
        )
    )


# =====================================
# KATEGORIYANI TANLASH
# =====================================

@router.message(F.text.startswith("🧫 "))
async def laboratory_category_handler(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

    if clinic_id is None:
        await message.answer(
            tr(
                language,
                "clinic_not_found",
                "Klinika ma'lumotlarini aniqlab bo'lmadi."
            )
        )
        return

    selected_category = message.text.removeprefix("🧫 ").strip()

    try:
        laboratory = load_laboratory(clinic_id)

    except Exception:
        logger.exception("Laboratoriya kategoriyasini olish xatosi")

        await message.answer(
            tr(
                language,
                "load_error",
                "Laboratoriya kategoriyasini olishda xatolik yuz berdi."
            )
        )
        return

    analyses = [
        item
        for item in laboratory
        if (
            item.get("category") or "Boshqa tahlillar"
        ).strip() == selected_category
    ]

    if not analyses:
        await message.answer(
            tr(
                language,
                "section_empty",
                "Bu kategoriyada hozircha tahlillar mavjud emas."
            ),
            reply_markup=create_category_menu(
                laboratory,
                language
            )
        )
        return

    prompt = tr(
        language,
        "choose_item",
        "Kerakli tahlilni tanlang:"
    )

    await message.answer(
        f"🧫 {selected_category.upper()}\n\n{prompt}",
        reply_markup=create_analysis_menu(
            analyses,
            language
        )
    )


# =====================================
# TANLANGAN TAHLIL HAQIDA MA'LUMOT
# =====================================

@router.message(F.text.regexp(r"^🧪 \d+ \|"))
async def laboratory_analysis_detail(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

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

        analysis_id = int(
            button_parts[0].replace("🧪", "").strip()
        )

        laboratory = load_laboratory(clinic_id)

        item = next(
            (
                analysis
                for analysis in laboratory
                if analysis["id"] == analysis_id
            ),
            None
        )

        if item is None:
            await message.answer(
                tr(
                    language,
                    "item_not_found",
                    "Bu tahlil topilmadi yoki o'chirilgan."
                ),
                reply_markup=create_category_menu(
                    laboratory,
                    language
                )
            )
            return

        # Baza ma'lumotlari o'z holicha ko'rsatiladi.
        name = item.get("name") or tr(language, "not_specified", "Ko'rsatilmagan")
        category = item.get("category") or tr(language, "not_specified", "Ko'rsatilmagan")
        description = item.get("description") or tr(language, "no_info", "Ma'lumot kiritilmagan")
        preparation = item.get("preparation") or tr(language, "no_info", "Ma'lumot kiritilmagan")

        price_text = format_price(item.get("price"), language)

        category_label = tr(language, "category", "Kategoriya")
        description_label = tr(language, "description", "Tavsif")
        preparation_label = tr(
            language,
            "preparation",
            "Tayyorlanish tartibi"
        )
        price_label = tr(
            language,
            "price",
            "Narxi"
        )

        response = (
            f"🧪 {name}\n\n"
            f"📂 {category_label}: {category}\n\n"
            f"📌 {description_label}:\n{description}\n\n"
            f"📋 {preparation_label}:\n{preparation}\n\n"
            f"💰 {price_label}: {price_text}"
        )

        await message.answer(
            response,
            reply_markup=create_analysis_menu(
                [item],
                language
            )
        )

    except Exception:
        logger.exception("Laboratoriya tahlilini chiqarish xatosi")

        await message.answer(
            tr(
                language,
                "load_error",
                "Tahlil ma'lumotlarini chiqarishda xatolik yuz berdi."
            )
        )


# =====================================
# KATEGORIYALARGA QAYTISH
# =====================================

@router.message(get_category_back_filter())
async def laboratory_categories_back(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)
    language = get_user_language(message)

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
        laboratory = load_laboratory(clinic_id)

        prompt = tr(
            language,
            "choose_item",
            "Laboratoriya kategoriyasini tanlang:"
        )

        await message.answer(
            prompt,
            reply_markup=create_category_menu(
                laboratory,
                language
            )
        )

    except Exception:
        logger.exception("Kategoriyalarga qaytish xatosi")

        await message.answer(
            tr(
                language,
                "load_error",
                "Kategoriyalarni yuklashda xatolik yuz berdi."
            )
        )


# =====================================
# BOSH MENYUGA QAYTISH
# =====================================

@router.message(get_text_filter("back_main"))
async def laboratory_back_to_main(message: Message):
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