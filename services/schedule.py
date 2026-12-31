"""Shifokor ish jadvalini o'qish (bot va admin panel uchun umumiy)."""
import re
from datetime import date, datetime, timedelta

TIME_SLOT_MINUTES = 30


def get_working_weekdays(working_days):
    day_numbers = {
        "dushanba": 0,
        "seshanba": 1,
        "chorshanba": 2,
        "payshanba": 3,
        "juma": 4,
        "shanba": 5,
        "yakshanba": 6,
    }

    # "Dushanba – Juma", "Dushanba-Juma" va "Dushanba, Chorshanba"
    # ko'rinishlari qo'llab-quvvatlanadi.
    weekdays = set()

    for part in (working_days or "").lower().split(","):
        days = [
            day_numbers.get(day.strip())
            for day in re.split("[-–—]", part)
        ]

        if None in days or len(days) > 2 or days[0] > days[-1]:
            return set()

        weekdays.update(range(days[0], days[-1] + 1))

    return weekdays


def generate_time_slots(working_hours):
    # "09:00 – 16:00", "09:00-16:00" va "09:00 16:00" qabul qilinadi.
    times = re.findall(r"\d{1,2}:\d{2}", working_hours or "")

    if len(times) != 2:
        return []

    try:
        start = datetime.strptime(times[0], "%H:%M").time()
        end = datetime.strptime(times[1], "%H:%M").time()
    except ValueError:
        return []

    current = datetime.combine(date.today(), start)
    finish = datetime.combine(date.today(), end)
    slots = []

    while current + timedelta(minutes=TIME_SLOT_MINUTES) <= finish:
        slots.append(current.strftime("%H:%M"))
        current += timedelta(minutes=TIME_SLOT_MINUTES)

    return slots


def schedule_error(working_days, working_hours):
    """Jadval botga tushunarli bo'lmasa, sababini, aks holda None qaytaradi."""
    if not get_working_weekdays(working_days):
        return (
            "Ish kunlari tushunarsiz. Namuna: \"Dushanba – Juma\" yoki "
            "\"Dushanba, Chorshanba, Juma\"."
        )

    if not generate_time_slots(working_hours):
        return "Ish vaqti tushunarsiz. Namuna: \"09:00 – 17:00\"."

    return None
