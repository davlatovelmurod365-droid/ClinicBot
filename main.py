
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message

from keyboards import get_main_menu

# Yangi qabulga yozilish routeri
from handlers.appointments import router as appointments_router

from handlers.doctors import router as doctors_router
from handlers.diagnostics import router as diagnostics_router
from handlers.operations import router as operations_router
from handlers.laboratory import router as laboratory_router
from handlers.patient_results import router as patient_results_router
from handlers.clinic_info import router as clinic_info_router
from handlers.ai_assistant import router as ai_assistant_router
from handlers import treatment

from repositories.clinic_settings_repository import (
    get_active_clinic_bots,
    get_clinic_settings,
)

from locales import uz


logging.basicConfig(level=logging.INFO)

dp = Dispatcher()


# =====================================
# ROUTERLARNI ULASH
# =====================================

# Qabulga yozilish routeri birinchi ulanadi.
dp.include_router(appointments_router)

dp.include_router(doctors_router)
dp.include_router(diagnostics_router)
dp.include_router(operations_router)
dp.include_router(laboratory_router)
dp.include_router(patient_results_router)
dp.include_router(clinic_info_router)
dp.include_router(treatment.router)
dp.include_router(ai_assistant_router)


# =====================================
# START HANDLER
# HOZIRCHA FAQAT O'ZBEK LOTIN
# =====================================

@dp.message(CommandStart())
async def start_handler(message: Message):

    bot = message.bot

    clinic_id = getattr(bot, "clinic_id", None)

    if clinic_id is None:
        await message.answer("Klinika aniqlanmadi.")
        return

    clinic = get_clinic_settings(clinic_id)

    if clinic:
        clinic_name = clinic[1]
    else:
        clinic_name = "Klinika"

    # Barcha bemorlar uchun vaqtincha o'zbek lotin tili.
    texts = uz.TEXTS

    clinic_menu = get_main_menu(
        clinic_id,
        "uz"
    )

    await message.answer(
        f"{texts['welcome'].format(clinic_name=clinic_name)}\n\n"
        f"{texts['demo_warning']}\n\n"
        f"{texts['select_section']}",
        reply_markup=clinic_menu
    )


# =====================================
# BARCHA BOTLARNI ISHGA TUSHIRISH
# =====================================

async def main():

    clinic_bots_data = get_active_clinic_bots()

    if not clinic_bots_data:
        print("❌ DB da faol botlar topilmadi!")
        return

    bots = []

    for clinic_data in clinic_bots_data:

        clinic_id = clinic_data["clinic_id"]
        token = clinic_data["token"]
        username = clinic_data["bot_username"]

        bot = Bot(token=token)

        # Klinikani botga biriktirish.
        bot.clinic_id = clinic_id

        bots.append(bot)

        print(
            f"✅ Bot tayyor: {username} "
            f"(Clinic ID: {clinic_id})"
        )

    print(f"\n🚀 {len(bots)} ta bot ishga tushmoqda...\n")

    try:
        await dp.start_polling(*bots)

    finally:
        for bot in bots:
            await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
