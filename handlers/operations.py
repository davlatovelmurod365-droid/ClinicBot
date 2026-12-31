import logging
from decimal import Decimal, InvalidOperation

from aiogram import Router, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)

from keyboards import get_main_menu
from repositories.operations_repository import get_all_operations

from services.translation_service import (
    get_text,
    get_text_filter,
    get_user_language,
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
        "uz": "⬅️ Kategoriyalarga qaytish",
        "uz_cyrl": "⬅️ Категорияларга қайтиш",
        "ru": "⬅️ Назад к категориям",
    }

    return translations.get(language, translations["uz"])


def get_category_back_filter():
    return F.text.in_([
        "⬅️ Kategoriyalarga qaytish",
        "⬅️ Категорияларга қайтиш",
        "⬅️ Назад к категориям",
    ])


# =====================================
# NARXNI FORMATLASH
# =====================================

def format_price(price, language="uz"):
    if price is None:
        return tr(language, "not_specified", "Narx belgilanmagan")

    try:
        amount = Decimal(str(price))
        formatted = f"{amount:,.0f}".replace(",", " ")

        currency = {
            "uz": "so'm",
            "uz_cyrl": "сўм",
            "ru": "сум",
        }.get(language, "so'm")

        return f"{formatted} {currency}"

    except (InvalidOperation, ValueError, TypeError):
        return str(price)


# =====================================
# BAZADAN OPERATSIYALARNI OLISH
# =====================================

def load_operations(clinic_id):
    if clinic_id is None:
        return []

    columns, rows = get_all_operations(clinic_id)

    if not rows:
        return []

    return [
        dict(zip(columns, row))
        for row in rows
    ]


# =====================================
# KATEGORIYANI ANIQLASH
# =====================================

def get_category(operation):
    return operation.get("category") or "Boshqa operatsiyalar"


# =====================================
# KATEGORIYALAR MENYUSI
# =====================================

def make_categories_keyboard(operations, language="uz"):
    categories = sorted({
        get_category(operation)
        for operation in operations
    })

    keyboard = []

    for index in range(0, len(categories), 2):
        row = [
            KeyboardButton(text=f"⚕️ {category}")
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
            "Operatsiya yo'nalishini tanlang..."
        )
    )


# =====================================
# OPERATSIYALAR MENYUSI
# =====================================

def make_operations_keyboard(operations, language="uz"):
    keyboard = []

    for operation in operations:
        button_text = (
            f"🏥 {operation['id']} | {operation['name']}"
        )

        keyboard.append([
            KeyboardButton(text=button_text)
        ])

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
            "Operatsiyani tanlang..."
        )
    )


# =====================================
# 1. OPERATSIYALAR BO'LIMINI OCHISH
# =====================================

@router.message(get_text_filter("operations"))
async def operations_handler(message: Message):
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
        operations = load_operations(clinic_id)

    except Exception:
        logger.exception("Operatsiyalarni olish xatosi")

        await message.answer(
            tr(
                language,
                "load_error",
                "Operatsiyalarni olishda xatolik yuz berdi."
            )
        )
        return

    if not operations:
        await message.answer(
            tr(
                language,
                "section_empty",
                "Hozircha operatsiyalar ro'yxati mavjud emas."
            ),
            reply_markup=get_main_menu(clinic_id, language)
        )
        return

    title = tr(
        language,
        "operations",
        "🏥 OPERATSIYALAR BO'LIMI"
    )

    prompt = tr(
        language,
        "choose_item",
        "Kerakli yo'nalishni tanlang:"
    )

    await message.answer(
        f"{title}\n\n{prompt}",
        reply_markup=make_categories_keyboard(
            operations,
            language
        )
    )


# =====================================
# 2. TANLANGAN KATEGORIYADAGI OPERATSIYALAR
# =====================================

@router.message(F.text.startswith("⚕️ "))
async def operation_category_handler(message: Message):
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

    selected_category = message.text.removeprefix("⚕️ ").strip()

    try:
        operations = load_operations(clinic_id)

    except Exception:
        logger.exception("Operatsiya kategoriyasini olish xatosi")

        await message.answer(
            tr(
                language,
                "load_error",
                "Operatsiyalarni olishda xatolik yuz berdi."
            )
        )
        return

    category_operations = [
        operation
        for operation in operations
        if get_category(operation) == selected_category
    ]

    if not category_operations:
        await message.answer(
            tr(
                language,
                "section_empty",
                "Bu yo'nalishda hozircha operatsiyalar mavjud emas."
            ),
            reply_markup=make_categories_keyboard(
                operations,
                language
            )
        )
        return

    prompt = tr(
        language,
        "choose_item",
        "Kerakli operatsiyani tanlang:"
    )

    await message.answer(
        f"⚕️ {selected_category}\n\n{prompt}",
        reply_markup=make_operations_keyboard(
            category_operations,
            language
        )
    )


# =====================================
# 3. TANLANGAN OPERATSIYA HAQIDA MA'LUMOT
# =====================================

@router.message(F.text.regexp(r"^🏥 \d+ \|"))
async def operation_detail_handler(message: Message):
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
        operation_id = int(
            message.text.split("|", 1)[0]
            .replace("🏥", "")
            .strip()
        )

    except (ValueError, IndexError):
        return

    try:
        operations = load_operations(clinic_id)

    except Exception:
        logger.exception("Operatsiyalarni olish xatosi")

        await message.answer(
            tr(
                language,
                "load_error",
                "Operatsiyalarni olishda xatolik yuz berdi."
            )
        )
        return

    operation = next(
        (
            item
            for item in operations
            if item["id"] == operation_id
        ),
        None
    )

    if operation is None:
        await message.answer(
            tr(
                language,
                "item_not_found",
                "Operatsiya topilmadi yoki mavjud emas."
            ),
            reply_markup=make_categories_keyboard(
                operations,
                language
            )
        )
        return

    # Klinikaga tegishli ma'lumotlar tarjima qilinmaydi.
    name = operation.get("name") or tr(language, "not_specified", "Noma'lum")
    category = get_category(operation)
    description = operation.get("description") or tr(language, "no_info", "Ma'lumot kiritilmagan")
    duration = operation.get("duration") or tr(language, "not_specified", "Belgilanmagan")
    preparation = operation.get("preparation") or tr(language, "no_info", "Ma'lumot kiritilmagan")
    price = format_price(operation.get("price"), language)

    category_label = tr(language, "category", "Yo'nalish")
    description_label = tr(language, "description", "Ma'lumot")
    preparation_label = tr(language, "preparation", "Tayyorgarlik")
    duration_label = tr(language, "duration", "Davomiyligi")
    price_label = tr(language, "price", "Narxi")

    warning = {
        "uz": (
            "⚠️ Operatsiya zarurati, xavflari, tayyorgarligi "
            "va yakuniy narxi shifokor ko'rigidan so'ng belgilanadi."
        ),
        "uz_cyrl": (
            "⚠️ Операция зарурати, хавфлари, тайёргарлиги "
            "ва якуний нархи шифокор кўригидан сўнг белгиланади."
        ),
        "ru": (
            "⚠️ Необходимость операции, риски, подготовка "
            "и окончательная стоимость определяются после осмотра врача."
        ),
    }.get(language)

    response = (
        f"🏥 {name}\n\n"
        f"⚕️ {category_label}: {category}\n\n"
        f"📌 {description_label}:\n{description}\n\n"
        f"📋 {preparation_label}:\n{preparation}\n\n"
        f"⏱ {duration_label}: {duration}\n\n"
        f"💰 {price_label}: {price}\n\n"
        f"{warning}"
    )

    category_operations = [
        item
        for item in operations
        if get_category(item) == category
    ]

    await message.answer(
        response,
        reply_markup=make_operations_keyboard(
            category_operations,
            language
        )
    )


# =====================================
# 4. KATEGORIYALAR RO'YXATIGA QAYTISH
# =====================================

@router.message(get_category_back_filter())
async def back_to_categories(message: Message):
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
        operations = load_operations(clinic_id)

    except Exception:
        logger.exception("Kategoriyalarni olish xatosi")

        await message.answer(
            tr(
                language,
                "load_error",
                "Kategoriyalarni olishda xatolik yuz berdi."
            )
        )
        return

    if not operations:
        await message.answer(
            tr(
                language,
                "section_empty",
                "Operatsiyalar ro'yxati hozircha bo'sh."
            ),
            reply_markup=get_main_menu(clinic_id, language)
        )
        return

    prompt = tr(
        language,
        "choose_item",
        "Kerakli operatsiya yo'nalishini tanlang:"
    )

    await message.answer(
        prompt,
        reply_markup=make_categories_keyboard(
            operations,
            language
        )
    )


# =====================================
# 5. BOSH MENYUGA QAYTISH
# =====================================

@router.message(get_text_filter("back_main"))
async def back_to_main(message: Message):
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
