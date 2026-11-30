
from decimal import Decimal, InvalidOperation

from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

from keyboards import get_main_menu
from repositories.operations_repository import get_all_operations

router = Router()


def format_price(price):
    """Narxni o'qishga qulay ko'rinishga keltirish."""
    if price is None:
        return "Narx belgilanmagan"

    try:
        amount = Decimal(str(price))
        formatted = f"{amount:,.0f}".replace(",", " ")
        return f"{formatted} so'm"
    except (InvalidOperation, ValueError, TypeError):
        return str(price)


def load_operations(clinic_id):
    """Bazadan faqat kerakli klinikaning operatsiyalarini olish."""
    if clinic_id is None:
        return []

    columns, rows = get_all_operations(clinic_id)

    if not rows:
        return []

    return [dict(zip(columns, row)) for row in rows]


def get_category(operation):
    return operation.get("category") or "Boshqa operatsiyalar"


def make_categories_keyboard(operations):
    categories = sorted({
        get_category(operation)
        for operation in operations
    })

    keyboard = []

    for index in range(0, len(categories), 2):
        row = [
            KeyboardButton(text=f"📂 {category}")
            for category in categories[index:index + 2]
        ]
        keyboard.append(row)

    keyboard.append([
        KeyboardButton(text="⬅️ Bosh menyu")
    ])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Operatsiya yo'nalishini tanlang..."
    )


def make_operations_keyboard(operations):
    keyboard = []

    for operation in operations:
        button_text = (
            f"🏥 {operation['id']} | {operation['name']}"
        )
        keyboard.append([
            KeyboardButton(text=button_text)
        ])

    keyboard.append([
        KeyboardButton(text="⬅️ Kategoriyalarga qaytish")
    ])

    keyboard.append([
        KeyboardButton(text="⬅️ Bosh menyu")
    ])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Operatsiyani tanlang..."
    )


# 1. Operatsiyalar bo'limini ochish
@router.message(F.text == "🏥 Operatsiyalar")
async def operations_handler(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)

    operations = load_operations(clinic_id)

    if not operations:
        await message.answer(
            "Hozircha operatsiyalar ro'yxati mavjud emas.",
            reply_markup=get_main_menu(clinic_id)
        )
        return

    await message.answer(
        "🏥 OPERATSIYALAR BO'LIMI\n\n"
        "Kerakli yo'nalishni tanlang:",
        reply_markup=make_categories_keyboard(operations)
    )


# 2. Tanlangan kategoriyadagi operatsiyalar
@router.message(F.text.startswith("📂 "))
async def operation_category_handler(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)

    selected_category = message.text[2:]
    operations = load_operations(clinic_id)

    category_operations = [
        operation
        for operation in operations
        if get_category(operation) == selected_category
    ]

    if not category_operations:
        await message.answer(
            "Bu yo'nalishda hozircha operatsiyalar mavjud emas.",
            reply_markup=make_categories_keyboard(operations)
        )
        return

    await message.answer(
        f"🏥 {selected_category}\n\n"
        "Kerakli operatsiyani tanlang:",
        reply_markup=make_operations_keyboard(category_operations)
    )


# 3. Tanlangan operatsiya haqida ma'lumot
@router.message(F.text.regexp(r"^🏥 \d+ \| "))
async def operation_detail_handler(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)

    try:
        operation_id = int(
            message.text.split("|", 1)[0]
            .replace("🏥", "")
            .strip()
        )
    except (ValueError, IndexError):
        return

    operations = load_operations(clinic_id)

    operation = next(
        (
            item for item in operations
            if item["id"] == operation_id
        ),
        None
    )

    if operation is None:
        await message.answer(
            "Operatsiya topilmadi yoki mavjud emas."
        )
        return

    name = operation.get("name") or "Noma'lum"
    category = get_category(operation)
    description = operation.get("description") or "Ma'lumot kiritilmagan"
    duration = operation.get("duration") or "Belgilanmagan"
    preparation = operation.get("preparation") or "Ma'lumot kiritilmagan"
    price = format_price(operation.get("price"))

    text = (
        f"🏥 {name}\n\n"
        f"📂 Yo'nalish: {category}\n\n"
        f"📌 Ma'lumot:\n{description}\n\n"
        f"📋 Tayyorgarlik:\n{preparation}\n\n"
        f"⏱ Davomiyligi: {duration}\n\n"
        f"💰 Narxi: {price}\n\n"
        "⚠️ Operatsiya zarurati, xavflari, tayyorgarligi "
        "va yakuniy narxi shifokor ko'rigidan so'ng belgilanadi."
    )

    await message.answer(
        text,
        reply_markup=make_operations_keyboard(
            [
                item for item in operations
                if get_category(item) == category
            ]
        )
    )


# 4. Kategoriyalar ro'yxatiga qaytish
@router.message(F.text == "⬅️ Kategoriyalarga qaytish")
async def back_to_categories(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)
    operations = load_operations(clinic_id)

    if not operations:
        await message.answer(
            "Operatsiyalar ro'yxati hozircha bo'sh.",
            reply_markup=get_main_menu(clinic_id)
        )
        return

    await message.answer(
        "Kerakli operatsiya yo'nalishini tanlang:",
        reply_markup=make_categories_keyboard(operations)
    )


# 5. Bosh menyuga qaytish
@router.message(F.text == "⬅️ Bosh menyu")
async def back_to_main(message: Message):
    clinic_id = getattr(message.bot, "clinic_id", None)

    await message.answer(
        "Bosh menyuga qaytdingiz. Kerakli bo'limni tanlang:",
        reply_markup=get_main_menu(clinic_id)
    )
