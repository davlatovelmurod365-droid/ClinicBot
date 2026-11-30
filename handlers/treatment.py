
from decimal import Decimal

from aiogram import Router, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)

from keyboards import get_main_menu
from repositories.treatment_repository import get_all_treatment

router = Router()


# =====================================
# BAZADAN MUOLAJALARNI OLISH
# =====================================

def load_treatment(clinic_id):
    columns, rows = get_all_treatment(clinic_id)

    return [
        dict(zip(columns, row))
        for row in rows
    ]


# =====================================
# NARXNI FORMATLASH
# =====================================

def format_price(price):

    if price is None:
        return "Ko'rsatilmagan"

    try:
        value = Decimal(str(price))
        formatted = f"{value:,.2f}"
        formatted = formatted.rstrip("0").rstrip(".")
        formatted = formatted.replace(",", " ")

        return f"{formatted} so'm"

    except Exception:
        return f"{price} so'm"


# =====================================
# MUOLAJALAR MENYUSI
# =====================================

def create_treatment_menu(treatments):

    keyboard = []
    row = []

    for item in treatments:

        treatment_id = item["id"]
        name = item.get("name") or "Nomsiz muolaja"

        button_text = f"💊 {treatment_id} | {name}"

        row.append(
            KeyboardButton(text=button_text)
        )

        if len(row) == 2:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    keyboard.append([
        KeyboardButton(text="⬅️ Bosh menyu")
    ])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Muolajani tanlang..."
    )


# =====================================
# DAVOLASH BO'LIMINI OCHISH
# =====================================

@router.message(F.text == "💊 Davolash")
async def treatment_handler(message: Message):

    print("\n========== TREATMENT HANDLER ==========")
    print("BUTTON:", repr(message.text))
    print(
        "BOT CLINIC ID:",
        getattr(message.bot, "clinic_id", None)
    )
    print("=======================================\n")

    clinic_id = getattr(message.bot, "clinic_id", None)

    if clinic_id is None:
        await message.answer(
            "Klinika ma'lumotlarini aniqlab bo'lmadi."
        )
        return

    try:
        treatments = load_treatment(clinic_id)

        print("TREATMENT COUNT:", len(treatments))
        print("TREATMENT DATA:", treatments)

    except Exception as e:
        print(f"Muolajalarni olish xatosi: {e}")

        await message.answer(
            "Muolajalar ma'lumotlarini olishda xatolik yuz berdi."
        )
        return

    if not treatments:
        await message.answer(
            "Hozircha ushbu klinikada muolajalar mavjud emas.",
            reply_markup=create_treatment_menu([])
        )
        return

    await message.answer(
        "💊 DAVOLASH VA MUOLAJALAR\n\n"
        "Kerakli muolajani tanlang:",
        reply_markup=create_treatment_menu(treatments)
    )


# =====================================
# TANLANGAN MUOLAJANI KO'RSATISH
# =====================================

@router.message(F.text.startswith("💊 "))
async def treatment_detail_handler(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)

    if clinic_id is None:
        await message.answer(
            "Klinika ma'lumotlarini aniqlab bo'lmadi."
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
                "Bu muolaja topilmadi yoki o'chirilgan."
            )
            return

        name = item.get("name") or "Ko'rsatilmagan"
        category = item.get("category") or "Ko'rsatilmagan"
        description = item.get("description") or "Ma'lumot kiritilmagan"
        duration = item.get("duration") or "Ko'rsatilmagan"
        preparation = item.get("preparation") or "Ma'lumot kiritilmagan"

        price_text = format_price(item.get("price"))

        text = (
            f"💊 {name}\n\n"
            f"📂 Kategoriya: {category}\n\n"
            f"📌 Tavsif:\n{description}\n\n"
            f"⏱ Davomiyligi: {duration}\n\n"
            f"📋 Tayyorlanish:\n{preparation}\n\n"
            f"💰 Narxi: {price_text}"
        )

        await message.answer(
            text,
            reply_markup=create_treatment_menu(treatments)
        )

    except Exception as e:
        print(f"Muolaja ma'lumotini chiqarish xatosi: {e}")

        await message.answer(
            "Muolaja ma'lumotini chiqarishda xatolik yuz berdi."
        )


# =====================================
# BOSH MENYUGA QAYTISH
# =====================================

@router.message(F.text == "⬅️ Bosh menyu")
async def treatment_back_to_main(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)

    clinic_menu = get_main_menu(clinic_id)

    await message.answer(
        "Bosh menyuga qaytdingiz. Kerakli bo'limni tanlang:",
        reply_markup=clinic_menu
    )
