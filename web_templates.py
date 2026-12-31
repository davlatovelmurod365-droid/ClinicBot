from datetime import date, datetime
from decimal import Decimal

from fastapi.templating import Jinja2Templates

from config import BASE_DIR

templates = Jinja2Templates(directory=BASE_DIR / "templates")


# Baza ustunlarining jadvallarda ko'rinadigan nomlari
COLUMN_LABELS = {
    "id": "ID",
    "clinic_id": "Klinika ID",
    "clinic_name": "Klinika",
    "name": "Nomi",
    "full_name": "Ism-familiya",
    "specialty": "Mutaxassislik",
    "experience": "Tajriba (yil)",
    "phone": "Telefon",
    "address": "Manzil",
    "landmark": "Mo'ljal",
    "working_days": "Ish kunlari",
    "working_hours": "Ish vaqti",
    "consultation_price": "Qabul narxi",
    "telegram_id": "Telegram ID",
    "birth_date": "Tug'ilgan sana",
    "patient_id": "Bemor ID",
    "test_name": "Tahlil",
    "result_text": "Natija",
    "result_date": "Natija sanasi",
    "doctor_name": "Shifokor",
    "latitude": "Kenglik",
    "longitude": "Uzunlik",
    "google_maps_url": "Google Maps",
    "yandex_maps_url": "Yandex Xarita",
    "created_at": "Qo'shilgan sana",
}


def column_label(name):
    return COLUMN_LABELS.get(name, name)


def cell(value):
    """Jadval katagidagi qiymatni o'qishga qulay qiladi."""
    if value is None or value == "":
        return "—"
    if isinstance(value, (date, datetime)):
        return value.strftime("%d.%m.%Y")
    if isinstance(value, Decimal):
        return f"{value:,.0f}".replace(",", " ")
    return value


templates.env.filters["column_label"] = column_label
templates.env.filters["cell"] = cell
templates.env.globals.update(dict=dict, zip=zip)
