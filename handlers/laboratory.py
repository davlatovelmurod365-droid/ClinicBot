
from decimal import Decimal, InvalidOperation

from aiogram import Router, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)

from keyboards import get_main_menu
from repositories.laboratory_repository import get_all_laboratory


router = Router()


# =====================================
# NARXNI FORMATLASH
# =====================================

def format_price(price):
    if price is None:
        return "Narx belgilanmagan"

    try:
        amount = Decimal(str(price))
        formatted = f"{amount:,.2f}".rstrip("0").rstrip(".")
        formatted = formatted.replace(",", " ")
        return f"{formatted} so'm"

    except (InvalidOperation, ValueError, TypeError):
        return f"{price} so'm"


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

def create_category_menu(laboratory):

    categories = get_categories(laboratory)

    keyboard = []

    for index in range(0, len(categories), 2):
        row = [
            KeyboardButton(text=f"🧫 {category}")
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
        input_field_placeholder="Tahlil kategoriyasini tanlang..."
    )


# =====================================
# TANLANGAN KATEGORIYADAGI TAHLILLAR
# =====================================

def create_analysis_menu(analyses):

    keyboard = []

    for index in range(0, len(analyses), 2):
        row = []

        for item in analyses[index:index + 2]:
            button_text = f"🧪 {item['id']} | {item['name']}"
            row.append(KeyboardButton(text=button_text))

        keyboard.append(row)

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
        input_field_placeholder="Kerakli tahlilni tanlang..."
    )


# =====================================
# LABORATORIYA BO'LIMINI OCHISH
# =====================================

@router.message(
    F.text.in_([
        "🧪 Laboratoriya",
        "🧪 Laboratoriya tahlillari"
    ])
)
async def laboratory_handler(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)

    if clinic_id is None:
        await message.answer(
            "Klinika ma'lumotlarini aniqlab bo'lmadi."
        )
        return

    try:
        laboratory = load_laboratory(clinic_id)

    except Exception as e:
        print(f"Laboratoriya ma'lumotlarini olish xatosi: {e}")

        await message.answer(
            "Laboratoriya ma'lumotlarini olishda xatolik yuz berdi."
        )
        return

    if not laboratory:
        await message.answer(
            "Hozircha laboratoriya tahlillari mavjud emas.",
            reply_markup=create_category_menu([])
        )
        return

    await message.answer(
        "🧪 LABORATORIYA BO'LIMI\n\n"
        "Kerakli tahlil kategoriyasini tanlang:",
        reply_markup=create_category_menu(laboratory)
    )


# =====================================
# KATEGORIYANI TANLASH
# =====================================

@router.message(F.text.startswith("🧫 "))
async def laboratory_category_handler(message: Message):

    # VAQTINCHALIK DIAGNOSTIKA
    print(">>> LABORATORY CATEGORY HANDLER:", repr(message.text))
    print(">>> CLINIC ID:", getattr(message.bot, "clinic_id", None))

    clinic_id = getattr(message.bot, "clinic_id", None)

    if clinic_id is None:
        await message.answer(
            "Klinika ma'lumotlarini aniqlab bo'lmadi."
        )
        return

    selected_category = message.text.removeprefix("🧫 ").strip()

    try:
        laboratory = load_laboratory(clinic_id)

    except Exception as e:
        print(f"Laboratoriya kategoriyasini olish xatosi: {e}")

        await message.answer(
            "Laboratoriya ma'lumotlarini olishda xatolik yuz berdi."
        )
        return

    analyses = [
        item
        for item in laboratory
        if (item.get("category") or "Boshqa tahlillar").strip()
        == selected_category
    ]

    if not analyses:
        await message.answer(
            "Bu kategoriyada hozircha tahlillar mavjud emas.",
            reply_markup=create_category_menu(laboratory)
        )
        return

    await message.answer(
        f"🧫 {selected_category.upper()}\n\n"
        "Kerakli tahlilni tanlang:",
        reply_markup=create_analysis_menu(analyses)
    )


# =====================================
# TANLANGAN TAHLIL HAQIDA MA'LUMOT
# =====================================

@router.message(F.text.regexp(r"^🧪 \d+ \|"))
async def laboratory_analysis_detail(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)

    if clinic_id is None:
        await message.answer(
            "Klinika ma'lumotlarini aniqlab bo'lmadi."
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
                "Bu tahlil topilmadi yoki o'chirilgan."
            )
            return

        name = item.get("name") or "Ko'rsatilmagan"
        category = item.get("category") or "Ko'rsatilmagan"
        description = item.get("description") or "Ma'lumot kiritilmagan"
        preparation = item.get("preparation") or "Ma'lumot kiritilmagan"
        price_text = format_price(item.get("price"))

        text = (
            f"🧪 {name}\n\n"
            f"📂 Kategoriya: {category}\n\n"
            f"📌 Tavsif:\n{description}\n\n"
            f"📋 Tayyorlanish tartibi:\n{preparation}\n\n"
            f"💰 Narxi: {price_text}"
        )

        await message.answer(
            text,
            reply_markup=create_analysis_menu([
                item
            ])
        )

    except Exception as e:
        print(f"Laboratoriya tahlilini chiqarish xatosi: {e}")

        await message.answer(
            "Tahlil ma'lumotlarini chiqarishda xatolik yuz berdi."
        )


# =====================================
# KATEGORIYALARGA QAYTISH
# =====================================

@router.message(F.text == "⬅️ Kategoriyalarga qaytish")
async def laboratory_categories_back(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)

    try:
        laboratory = load_laboratory(clinic_id)

        await message.answer(
            "Laboratoriya kategoriyasini tanlang:",
            reply_markup=create_category_menu(laboratory)
        )

    except Exception as e:
        print(f"Kategoriyalarga qaytish xatosi: {e}")

        await message.answer(
            "Kategoriyalarni yuklashda xatolik yuz berdi."
        )


# =====================================
# BOSH MENYUGA QAYTISH
# =====================================

@router.message(F.text == "⬅️ Bosh menyu")
async def laboratory_back_to_main(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)

    clinic_menu = get_main_menu(clinic_id)

    await message.answer(
        "Bosh menyuga qaytdingiz. Kerakli bo'limni tanlang:",
        reply_markup=clinic_menu
    )
