
from aiogram import F

from locales import uz, uz_cyrl, ru
from services.language_service import get_language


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
    return "uz"
