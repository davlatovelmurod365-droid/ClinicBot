
import logging
import re

from aiogram import F

from locales import uz, uz_cyrl, ru
from services.language_service import get_language


logger = logging.getLogger(__name__)

LOCALES = {
    "uz": uz,
    "uz_cyrl": uz_cyrl,
    "ru": ru,
}


# Mutaxassisliklarning uch tildagi nomlari.
SPECIALTY_NAMES = {
    "Oftalmolog": {
        "uz": "Oftalmolog",
        "uz_cyrl": "Офтальмолог",
        "ru": "Офтальмолог",
    },
    "LOR": {
        "uz": "LOR",
        "uz_cyrl": "ЛОР",
        "ru": "ЛОР",
    },
    "Terapevt": {
        "uz": "Terapevt",
        "uz_cyrl": "Терапевт",
        "ru": "Терапевт",
    },
    "Xirurg": {
        "uz": "Xirurg",
        "uz_cyrl": "Жарроҳ",
        "ru": "Хирург",
    },
    "Kardiolog": {
        "uz": "Kardiolog",
        "uz_cyrl": "Кардиолог",
        "ru": "Кардиолог",
    },
    "Travmatolog": {
        "uz": "Travmatolog",
        "uz_cyrl": "Травматолог",
        "ru": "Травматолог",
    },
    "Pediatr": {
        "uz": "Pediatr",
        "uz_cyrl": "Педиатр",
        "ru": "Педиатр",
    },
    "Urolog": {
        "uz": "Urolog",
        "uz_cyrl": "Уролог",
        "ru": "Уролог",
    },
    "Ginekolog": {
        "uz": "Ginekolog",
        "uz_cyrl": "Гинеколог",
        "ru": "Гинеколог",
    },
    "Nevrolog": {
        "uz": "Nevrolog",
        "uz_cyrl": "Невролог",
        "ru": "Невролог",
    },
}


def get_text(language, key, default=None):
    """Kerakli til bo'yicha matnni qaytaradi."""
    locale = LOCALES.get(language, uz)
    return locale.TEXTS.get(key, default if default is not None else key)


def get_text_filter(key):
    """
    Barcha tillardagi bir xil tugma vazifasini bajaradigan
    matnlarni taniydi.
    """
    values = {
        locale.TEXTS[key]
        for locale in LOCALES.values()
        if key in locale.TEXTS
    }

    return F.text.in_(values)


def get_specialty_name(specialty_key, language):
    """Mutaxassislik nomini tanlangan tilda qaytaradi."""
    names = SPECIALTY_NAMES.get(specialty_key, {})
    return names.get(language, names.get("uz", specialty_key))


def get_specialty_key(message_text):
    """Uch tildagi mutaxassislik nomidan asl kalitni topadi."""
    for specialty_key, translations in SPECIALTY_NAMES.items():
        if message_text in translations.values():
            return specialty_key

    return None


def get_specialty_filter():
    """Uch tildagi barcha mutaxassislik nomlarini taniydi."""
    values = {
        name
        for translations in SPECIALTY_NAMES.values()
        for name in translations.values()
    }

    return F.text.in_(values)


def get_user_language(message):
    """
    Bemor tanlagan til (bazadan, klinika va Telegram ID bo'yicha).
    Til o'qilmasa, bot to'xtab qolmasligi uchun o'zbek lotin ishlatiladi.
    """
    clinic_id = getattr(message.bot, "clinic_id", None)

    try:
        return get_language(clinic_id, message.from_user.id)
    except Exception:
        logger.exception("Bemor tilini o'qishda xato")
        return "uz"


def get_all_values(key):
    """Bitta tugmaning barcha tillardagi matnlari."""
    return tuple(dict.fromkeys(
        locale.TEXTS[key] for locale in LOCALES.values()
    ))


def get_prefix_filter(key):
    """Matni shu so'z bilan boshlanadigan tugmalarni barcha tillarda taniydi."""
    return F.text.startswith(get_all_values(key))


def format_date(day, language):
    """Masalan: 5-yanvar, dushanba"""
    locale = LOCALES.get(language, uz)

    return locale.DATE_FORMAT.format(
        day=day.day,
        month=locale.MONTHS[day.month - 1],
        weekday=locale.WEEKDAYS[day.weekday()].lower(),
    )


def format_money(price, language):
    """Masalan: 150 000 so'm"""
    if price is None:
        return get_text(language, "not_specified")

    return f"{price:,.0f}".replace(",", " ") + " " + get_text(language, "currency")


def translate_days(text, language):
    """Bazada o'zbekcha yozilgan ish kunlarini tanlangan tilda ko'rsatadi."""
    target = LOCALES.get(language, uz).WEEKDAYS

    def replace(match):
        for index, name in enumerate(uz.WEEKDAYS):
            if name.lower() == match.group(0).lower():
                return target[index]

    return re.sub(r"\b(" + "|".join(uz.WEEKDAYS) + r")\b", replace, text, flags=re.I)
