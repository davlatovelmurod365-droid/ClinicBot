
from aiogram import Router, F
from aiogram.types import Message

from keyboards import AI_BUTTON
from services.ai_service import ask_ai


router = Router()

# AI bilan suhbatni boshlagan foydalanuvchilar
active_ai_chats = set()


# =========================
# AI YORDAMCHINI BOSHLASH
# =========================

@router.message(F.text == AI_BUTTON)
async def start_ai_assistant(message: Message):

    bot_id = message.bot.id
    chat_id = message.chat.id

    active_ai_chats.add((bot_id, chat_id))

    await message.answer(
    "🤖 Assalomu alaykum!\n\n"
    "Men klinika AI yordamchisiman.\n"
    "Sizga shifokorlar, mutaxassisliklar, "
    "laboratoriya tahlillari, diagnostika xizmatlari "
    "va ularning narxlari haqida ma'lumot beraman.\n\n"
    "Savolingizni yozing. Sizga yordam berishdan mamnunman!"
)


# =========================
# AI SUHBATINI YAKUNLASH
# =========================

@router.message(F.text == "Bekor qilish")
async def stop_ai_assistant(message: Message):

    key = (message.bot.id, message.chat.id)

    active_ai_chats.discard(key)

    await message.answer(
        "✅ AI yordamchi bilan suhbat yakunlandi."
    )


# =========================
# BEMOR SAVOLIGA JAVOB
# =========================

@router.message(F.text)
async def process_ai_question(message: Message):

    key = (message.bot.id, message.chat.id)

    if key not in active_ai_chats:
        return

    bot = message.bot
    clinic_id = getattr(bot, "clinic_id", None)

    if not clinic_id:
        await message.answer(
            "⚠️ Klinika ma'lumotlarini aniqlab bo'lmadi."
        )
        return

    await message.bot.send_chat_action(
        chat_id=message.chat.id,
        action="typing"
    )

    answer = await ask_ai(
        clinic_id=clinic_id,
        prompt=message.text
    )

    await message.answer(answer)
