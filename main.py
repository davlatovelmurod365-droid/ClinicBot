import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message

from keyboards import get_main_menu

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
    get_clinic_settings
)

logging.basicConfig(level=logging.INFO)

dp = Dispatcher()


# =========================
# ROUTERLARNI ULASH
# =========================

dp.include_router(doctors_router)
dp.include_router(diagnostics_router)
dp.include_router(operations_router)
dp.include_router(laboratory_router)
dp.include_router(patient_results_router)
dp.include_router(clinic_info_router)
dp.include_router(treatment.router)
dp.include_router(ai_assistant_router)

# =========================
# START HANDLER
# =========================

@dp.message(CommandStart())
async def start_handler(message: Message):

    bot = message.bot

    clinic_id = getattr(bot, "clinic_id", None)

    clinic = get_clinic_settings(clinic_id) if clinic_id else None

    if clinic:
        clinic_name = clinic[1]
    else:
        clinic_name = "Klinika"

    # Klinikaga tegishli dinamik menyu
    clinic_menu = get_main_menu(clinic_id)

    await message.answer(
        f"🏥 {clinic_name} klinikasiga xush kelibsiz!\n\n"
        "⚠️ Bu demo loyiha. Ma'lumotlar namunaviy.\n\n"
        "Kerakli bo'limni tanlang:",
        reply_markup=clinic_menu
    )


# =========================
# BARCHA BOTLARNI ISHGA TUSHIRISH
# =========================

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

        # Klinikani botga biriktirish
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