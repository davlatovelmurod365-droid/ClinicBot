
from aiogram import Router, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)

from keyboards import get_main_menu
from repositories.diagnostics_repository import get_all_diagnostics

router = Router()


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

def create_diagnostics_menu(diagnostics):

    keyboard = []
    row = []

    for item in diagnostics:
        diagnostic_id = item["id"]
        name = item["name"]

        button_text = f"🩻 {diagnostic_id} | {name}"

        row.append(KeyboardButton(text=button_text))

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
        input_field_placeholder="Diagnostika xizmatini tanlang..."
    )


# =====================================
# DIAGNOSTIKA BO'LIMINI OCHISH
# =====================================

@router.message(F.text == "🔬 Diagnostika")
async def diagnostics_handler(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)

    if clinic_id is None:
        await message.answer(
            "Klinika ma'lumotlarini aniqlab bo'lmadi."
        )
        return

    try:
        diagnostics = load_diagnostics(clinic_id)

    except Exception as e:
        print(f"Diagnostika ma'lumotlarini olish xatosi: {e}")

        await message.answer(
            "Diagnostika ma'lumotlarini olishda xatolik yuz berdi."
        )
        return

    if not diagnostics:
        await message.answer(
            "Hozircha ushbu klinikada diagnostika xizmatlari mavjud emas.",
            reply_markup=create_diagnostics_menu([])
        )
        return

    await message.answer(
        "🔬 DIAGNOSTIKA BO'LIMI\n\n"
        "Kerakli tekshiruv xizmatini tanlang:",
        reply_markup=create_diagnostics_menu(diagnostics)
    )


# =====================================
# TANLANGAN DIAGNOSTIKA HAQIDA MA'LUMOT
# =====================================

@router.message(F.text.startswith("🩻 "))
async def diagnostic_detail_handler(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)

    if clinic_id is None:
        await message.answer(
            "Klinika ma'lumotlarini aniqlab bo'lmadi."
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
                "Bu diagnostika xizmati topilmadi yoki o'chirilgan."
            )
            return

        name = item.get("name") or "Ko'rsatilmagan"
        category = item.get("category") or "Ko'rsatilmagan"
        description = item.get("description") or "Ma'lumot kiritilmagan"
        preparation = item.get("preparation") or "Ma'lumot kiritilmagan"

        price = item.get("price")

        if price is not None:
            try:
                from decimal import Decimal

                price_value = f"{Decimal(str(price)):,.2f}"
                price_value = price_value.rstrip("0").rstrip(".")
                price_value = price_value.replace(",", " ")

                price_text = f"{price_value} so'm"

            except Exception:
                price_text = f"{price} so'm"
        else:
            price_text = "Ko'rsatilmagan"

        text = (
            f"🔬 {name}\n\n"
            f"📂 Kategoriya: {category}\n\n"
            f"📌 Tavsif:\n{description}\n\n"
            f"📋 Tayyorlanish:\n{preparation}\n\n"
            f"💰 Narxi: {price_text}"
        )

        await message.answer(
            text,
            reply_markup=create_diagnostics_menu(diagnostics)
        )

    except Exception as e:
        print(f"Diagnostika ma'lumotini chiqarish xatosi: {e}")

        await message.answer(
            "Diagnostika ma'lumotini chiqarishda xatolik yuz berdi."
        )


# =====================================
# BOSH MENYUGA QAYTISH
# =====================================

@router.message(F.text == "⬅️ Bosh menyu")
async def back_to_main(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)

    clinic_menu = get_main_menu(clinic_id)

    await message.answer(
        "Bosh menyuga qaytdingiz. Kerakli bo'limni tanlang:",
        reply_markup=clinic_menu
    )
