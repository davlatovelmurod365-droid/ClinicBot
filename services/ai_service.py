
import os
import re
import asyncio
import logging
from difflib import get_close_matches

from dotenv import load_dotenv
from google import genai

from repositories.clinic_settings_repository import (
    get_clinic_ai_status,
    get_clinic_admin_ai_status
)

from services.clinic_ai_context import get_clinic_ai_context


# =====================================
# LOG SOZLAMALARI
# =====================================

logger = logging.getLogger(__name__)


# =====================================
# GEMINI SOZLAMALARI
# =====================================

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

AI_MODEL = "gemini-3.5-flash"

client = genai.Client(api_key=API_KEY) if API_KEY else None


# =====================================
# SAVOLNI TOZALASH
# =====================================

def normalize_text(text: str) -> str:
    """Savol matnini qidirish uchun normallashtiradi."""

    text = text.lower().strip()
    text = text.replace("o‘", "o").replace("o'", "o")
    text = text.replace("g‘", "g").replace("g'", "g")

    text = re.sub(r"[^a-zа-яё0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text


# =====================================
# IMLO XATOLARINI ANIQLASH
# =====================================

WORD_ALIASES = {
    "laboratoriya": [
        "laboratoriya", "labaratoriya", "laboratoriya",
        "analiz", "analizi", "tahlil", "tahlillar",
        "qon analizi", "qon tahlili"
    ],

    "diagnostics": [
        "diagnostika", "uzi", "uzy", "rentgen",
        "mrt", "kt", "ekg", "eeg", "echo",
        "tekshiruv", "tekshiruvlar"
    ],

    "treatment": [
        "muolaja", "muolajalar", "davolash",
        "massaj", "fizioterapiya", "muolaja narxi"
    ],

    "operations": [
        "operatsiya", "operatsiyalar", "operatsya",
        "operatsiyalar", "jarrohlik", "operatsiya narxi"
    ],

    "doctors": [
        "shifokor", "shifokorlar", "doktor",
        "vrach", "mutaxassis", "mutaxassislik",
        "kardiolog", "terapevt", "lor", "xirurg",
        "nevrolog", "pediatr", "ginekolog", "urolog",
        "oftalmolog", "travmatolog"
    ],

    "clinic": [
        "klinika", "manzil", "telefon", "ish vaqti",
        "qayerda", "adres", "aloqa", "ishlaydi"
    ]
}


def correct_known_words(text: str) -> str:
    """
    Lug'atdagi so'zlarni tekshiradi.
    Faqat yetarlicha o'xshash va uzun so'zlarni almashtiradi.
    """

    words = text.split()
    corrected_words = []

    vocabulary = set()

    for aliases in WORD_ALIASES.values():
        for alias in aliases:
            for word in alias.split():
                vocabulary.add(word)

    for word in words:
        if word in vocabulary or len(word) < 5:
            corrected_words.append(word)
            continue

        matches = get_close_matches(
            word,
            vocabulary,
            n=1,
            cutoff=0.78
        )

        corrected_words.append(matches[0] if matches else word)

    return " ".join(corrected_words)


# =====================================
# SAVOL QAYSI BO'LIMGA TEGISHLI?
# =====================================

def detect_ai_section(prompt: str):
    """Bemor savoliga mos klinika bo'limini aniqlaydi."""

    normalized = normalize_text(prompt)
    corrected = correct_known_words(normalized)

    # Avval aniq iboralarni tekshiramiz.
    section_phrases = {
        "clinic": [
            "klinika", "manzil", "telefon",
            "ish vaqti", "qayerda", "adres"
        ],

        "operations": [
            "operatsiya", "operatsiyalar",
            "operatsya", "jarrohlik"
        ],

        "laboratory": [
            "laboratoriya", "analiz",
            "tahlil", "qon analizi", "qon tahlili"
        ],

        "diagnostics": [
            "diagnostika", "uzi", "uzy",
            "rentgen", "mrt", "kt", "ekg", "eeg"
        ],

        "treatment": [
            "muolaja", "davolash",
            "massaj", "fizioterapiya"
        ],

        "doctors": [
            "shifokor", "doktor", "vrach",
            "mutaxassis", "kardiolog",
            "terapevt", "nevrolog", "pediatr",
            "ginekolog", "urolog", "oftalmolog",
            "travmatolog", "xirurg", "lor"
        ]
    }

    matches = []

    for section, phrases in section_phrases.items():
        for phrase in phrases:
            if (
                phrase in normalized
                or phrase in corrected
            ):
                matches.append(section)
                break

    # Bir nechta bo'lim aniqlansa, taxmin qilmaymiz.
    if len(matches) == 1:
        return matches[0]

    # Hech qanday bo'lim aniqlanmasa yoki savol aralash bo'lsa.
    return None


# =====================================
# GEMINI KO'RSATMALARI
# =====================================

SYSTEM_INSTRUCTIONS = """
Siz xususiy klinikaning professional AI yordamchisisiz.

ASOSIY QOIDALAR:

- Faqat sizga yuborilgan klinika ma'lumotlaridan foydalaning.
- Faqat tanlangan bo'lim haqida javob bering.
- Boshqa bo'limlar haqida ma'lumot qo'shmang.
- Narxlar va telefon raqamlarini o'zgartirmang.
- Bazada yo'q ma'lumotni o'ylab topmang.
- Ma'lumot topilmasa, bu haqda ochiq ayting.
- Foydalanuvchining imlo xatolarini tushunishga harakat qiling.
- Javobni so'rov oxirida ko'rsatilgan tilda yozing.
- Sodda, qisqa va xushmuomala bo'ling.
- Markdown belgilaridan foydalanmang.

TIBBIY XAVFSIZLIK:

- Tashxis qo'ymang.
- Dori yoki dori dozalarini tavsiya qilmang.
- Bemorni shifokor ko'rigiga yo'naltiring.
- Kuchli ko'krak og'rig'i, nafas qisilishi,
  hushdan ketish yoki kuchli qon ketishda
  tez yordamga murojaat qilishni tavsiya qiling.

Klinika ma'lumotlari demo bo'lsa,
ularning demo ekanligini eslatib o'ting.
"""


SECTION_NAMES = {
    "clinic": "KLINIKA MA'LUMOTLARI",
    "doctors": "SHIFOKORLAR VA MUTAXASSISLIKLAR",
    "laboratory": "LABORATORIYA TAHLILLARI",
    "diagnostics": "DIAGNOSTIKA XIZMATLARI",
    "treatment": "MUOLAJALAR",
    "operations": "OPERATSIYALAR"
}


# =====================================
# GEMINI XATOLARINI ANIQLASH
# =====================================

def is_quota_error(error_text: str) -> bool:
    text = error_text.lower()

    return (
        "429" in text
        or "resource_exhausted" in text
        or "quota" in text
    )


def is_temporary_error(error_text: str) -> bool:
    text = error_text.lower()

    temporary_markers = [
        "500",
        "502",
        "503",
        "504",
        "timeout",
        "timed out",
        "connection",
        "temporarily unavailable",
        "internal server error"
    ]

    return any(
        marker in text
        for marker in temporary_markers
    )


# =====================================
# AI SAVOLIGA JAVOB
# =====================================

ANSWER_LANGUAGES = {
    "uz": "o'zbek tili, lotin yozuvi",
    "uz_cyrl": "o'zbek tili, kirill yozuvi",
    "ru": "rus tili",
}


async def ask_ai(clinic_id: int, prompt: str, language: str = "uz") -> str:

    # 1. KIRUVCHI MA'LUMOTLARNI TEKSHIRISH

    if clinic_id is None or not isinstance(clinic_id, int) or clinic_id <= 0:
        return "Klinika ma'lumotlarini aniqlab bo'lmadi."

    if not prompt or not prompt.strip():
        return "Iltimos, savolingizni yozing."

    if len(prompt) > 2000:
        return "Savolingiz juda uzun. Iltimos, qisqaroq yozing."

    if client is None:
        logger.error("GEMINI_API_KEY topilmadi.")
        return "AI xizmati hozircha sozlanmagan."

    # 2. AI RUXSATLARINI TEKSHIRISH

    try:
        platform_ai_enabled = get_clinic_ai_status(clinic_id)
        clinic_ai_enabled = get_clinic_admin_ai_status(clinic_id)

    except Exception:
        logger.exception(
            "AI ruxsatlarini tekshirishda xato. Clinic ID: %s",
            clinic_id
        )
        return "AI xizmatini tekshirishda muammo yuz berdi."

    if not platform_ai_enabled or not clinic_ai_enabled:
        return "Ushbu klinikada AI yordamchisi hozircha faol emas."

    # 3. SAVOL BO'LIMINI ANIQLASH

    section = detect_ai_section(prompt)

    if section is None:
        return (
            "Savolingiz qaysi xizmatga tegishli ekanini "
            "aniqlashtirib bera olasizmi?\n\n"
            "Masalan: laboratoriya, diagnostika, "
            "muolaja, operatsiya yoki shifokor haqida."
        )

    # 4. FAQAT KERAKLI BO'LIM MA'LUMOTLARINI OLISH

    try:
        clinic_context = get_clinic_ai_context(
            clinic_id,
            section=section
        )

    except Exception:
        logger.exception(
            "Klinika AI ma'lumotlarini olishda xato. Clinic ID: %s",
            clinic_id
        )
        return "Klinika ma'lumotlarini olishda muammo yuz berdi."

    if not clinic_context.strip():
        return "Ushbu bo'lim bo'yicha ma'lumot topilmadi."

    # 5. GEMINI UCHUN SO'ROV

    full_prompt = f"""
{SYSTEM_INSTRUCTIONS}

TANLANGAN BO'LIM:
{SECTION_NAMES[section]}

KLINIKA MA'LUMOTLARI:
{clinic_context}

BEMOR SAVOLI:
{prompt}

JAVOB BERISH:
1. Faqat tanlangan bo'limdan foydalaning.
2. Bemor savoliga bevosita javob bering.
3. Narx va ma'lumotlarni o'zgartirmang.
4. Ma'lumot yetarli bo'lmasa, buni ayting.
5. Javob tili: {ANSWER_LANGUAGES.get(language, ANSWER_LANGUAGES["uz"])}.
"""

    # 6. GEMINI SO'ROVI

    max_attempts = 3

    for attempt in range(max_attempts):

        try:
            response = await client.aio.models.generate_content(
                model=AI_MODEL,
                contents=full_prompt
            )

            answer = response.text

            if not answer or not answer.strip():
                return "AI hozircha javob qaytarmadi. Qayta urinib ko'ring."

            answer = answer.replace("**", "")
            answer = answer.replace("__", "")
            answer = answer.replace("```", "")
            answer = answer.replace("`", "")

            return answer.strip()

        except Exception as e:

            error_text = str(e)

            if is_quota_error(error_text):
                logger.warning(
                    "Gemini API limiti tugadi. Clinic ID: %s",
                    clinic_id
                )

                return (
                    "AI yordamchiga murojaatlar limiti "
                    "vaqtincha tugagan.\n\n"
                    "Iltimos, birozdan keyin qayta urinib ko'ring."
                )

            if (
                not is_temporary_error(error_text)
                or attempt == max_attempts - 1
            ):
                logger.exception(
                    "Gemini so'rovida xato. Clinic ID: %s",
                    clinic_id
                )

                return (
                    "AI xizmatida vaqtinchalik muammo bor. "
                    "Iltimos, keyinroq urinib ko'ring."
                )

            wait_time = 2 ** (attempt + 1)

            logger.warning(
                "Gemini vaqtinchalik xatosi. "
                "%s soniyadan keyin qayta urinish.",
                wait_time
            )

            await asyncio.sleep(wait_time)

    return "AI xizmatida vaqtinchalik muammo bor."
