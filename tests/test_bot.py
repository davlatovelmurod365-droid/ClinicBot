"""Telegram bot: menyu, bo'limlar, natijalar va qabulga yozilish."""
import asyncio
from datetime import date, timedelta

import pytest


def add_patient(db, clinic_id=1, phone="+998 90 123 45 67"):
    patient = db.execute("INSERT INTO patients (clinic_id, full_name, phone) "
                         "VALUES (%s, 'Bemor', %s) RETURNING id", (clinic_id, phone)).fetchone()[0]
    db.execute("INSERT INTO patient_results (clinic_id, patient_id, test_name, result_text) "
               "VALUES (%s, %s, 'Qon', 'MAXFIY')", (clinic_id, patient))
    return patient


def test_start_and_dynamic_menu(chat, db):
    bot = chat(2)
    assert "Klinika B" in bot.send("/start")
    assert "🏥 Operatsiyalar" in bot.buttons()
    db.execute("""UPDATE clinic_bot_settings SET enabled_buttons='["doctors"]' WHERE clinic_id=2""")
    bot.send("/start")
    assert bot.buttons() == ["👨‍⚕️ Shifokorlar", "🌐 Tilni o‘zgartirish"]


def test_sections_show_only_own_clinic(chat, db):
    for clinic_id in (1, 2):
        for table in ("diagnostics", "laboratory", "treatment", "operations"):
            db.execute(f"INSERT INTO {table} (clinic_id, name, category, price) "
                       f"VALUES (%s, %s, %s, 1000)",
                       (clinic_id, f"Xizmat{clinic_id}", f"Tur{clinic_id}"))
    bot = chat(1)
    for section in ("🔬 Diagnostika", "🧪 Laboratoriya", "💊 Davolash", "🏥 Operatsiyalar"):
        assert bot.send(section)
        shown = " ".join(bot.buttons())
        assert "1" in shown and "Xizmat2" not in shown and "Tur2" not in shown
    bot.send("👨‍⚕️ Shifokorlar")
    answer = bot.send("Kardiolog")
    assert "Shifokor Klinika A" in answer and "Klinika B" not in answer
    # Boshqa klinika xizmatining ID raqami bilan so'rov
    foreign = db.execute("SELECT id FROM diagnostics WHERE clinic_id=2").fetchone()[0]
    assert "Xizmat2" not in bot.send(f"🩻 {foreign} | x")


def test_own_contact_opens_results(chat, db):
    add_patient(db)
    bot = chat(1, user_id=500)
    bot.send("📄 Natijalarim")
    assert "bog‘landi" in bot.send(contact={
        "phone_number": "998901234567", "first_name": "B", "user_id": 500})
    assert "MAXFIY" in bot.send("📚 Natijalar tarixi")


@pytest.mark.parametrize("user_id", [None, 777])
def test_foreign_contact_is_rejected(chat, db, user_id):
    """Birovning raqamini kontakt qilib yuborib natijasini ko'rib bo'lmaydi."""
    add_patient(db)
    bot = chat(1, user_id=500)
    contact = {"phone_number": "998901234567", "first_name": "B"}
    if user_id:
        contact["user_id"] = user_id
    bot.send(contact=contact)
    assert db.execute("SELECT telegram_id FROM patients").fetchone()[0] is None
    assert "MAXFIY" not in bot.send("📚 Natijalar tarixi")


def test_results_are_isolated_between_clinics(chat, db):
    add_patient(db, clinic_id=2)
    bot = chat(1, user_id=500)
    bot.send(contact={"phone_number": "998901234567", "first_name": "B", "user_id": 500})
    assert "MAXFIY" not in bot.send("📚 Natijalar tarixi")


def test_long_history_is_split(chat, db):
    patient = add_patient(db)
    db.execute("UPDATE patients SET telegram_id=500")
    for _ in range(5):
        db.execute("INSERT INTO patient_results (clinic_id, patient_id, test_name, result_text) "
                   "VALUES (1, %s, 'Qon', %s)", (patient, "a" * 2000))
    bot = chat(1)
    bot.send("📚 Natijalar tarixi")
    assert bot.session.sent and all(len(m.text) <= 4096 for m in bot.session.sent)


def book(bot, day=None, time="10:00", name="Ali Valiyev"):
    day = day or date.today() + timedelta(days=1)
    bot.send("📅 Qabulga yozilish")
    bot.send("Kardiolog")
    bot.send("Shifokor Klinika A")
    bot.send(day.isoformat())
    bot.send(time)
    bot.send(name)
    bot.send("+998901234567")
    return bot.send("✅ Tasdiqlash")


def test_booking_and_cancel(chat, db):
    bot = chat(1)
    assert "qabul qilindi" in book(bot)
    appointment, clinic = db.execute("SELECT id, clinic_id FROM appointments").fetchone()
    assert clinic == 1
    bot.send("📋 Mening qabullarim")
    button = next(b for b in bot.buttons() if b.startswith("❌ Bekor qilish #"))
    bot.send(button)
    assert db.execute("SELECT status FROM appointments").fetchone()[0] == "cancelled"


def test_slot_cannot_be_booked_twice(chat, db):
    first, second = chat(1, user_id=1), chat(1, user_id=2)
    book(first)
    day = date.today() + timedelta(days=1)
    for text in ("📅 Qabulga yozilish", "Kardiolog", "Shifokor Klinika A", day.isoformat()):
        second.send(text)
    assert "10:00" not in second.buttons() and "10:30" in second.buttons()


def test_database_blocks_parallel_booking(db):
    import psycopg
    from repositories.appointment_repository import create_appointment
    from datetime import time
    doctor = db.execute("SELECT id FROM doctors WHERE clinic_id=1").fetchone()[0]
    args = (1, doctor, 5, "Ali", "1", date.today(), time(10), 1)
    assert create_appointment(*args)[1] == 1
    with pytest.raises(psycopg.errors.UniqueViolation):
        create_appointment(*args)


def test_foreign_patient_cannot_cancel_or_pay(chat, db):
    book(chat(1, user_id=1))
    appointment = db.execute("SELECT id FROM appointments").fetchone()[0]
    other = chat(1, user_id=2)
    other.send(f"💳 Demo to'lov #{appointment}")
    assert db.execute("SELECT status, payment_status FROM appointments").fetchone() == ("pending", "unpaid")


def test_menu_button_leaves_booking(chat, db):
    """Yozilish paytida menyu yoki /start bosilsa, bot qotib qolmasligi kerak."""
    bot = chat(1)
    bot.send("📅 Qabulga yozilish")
    assert "SHIFOKORLAR" in bot.send("👨‍⚕️ Shifokorlar")
    bot.send("📅 Qabulga yozilish")
    bot.send("/start")
    assert "SHIFOKORLAR" in bot.send("👨‍⚕️ Shifokorlar")


def test_contact_and_non_text_during_booking(chat, db):
    bot = chat(1)
    day = date.today() + timedelta(days=1)
    for text in ("📅 Qabulga yozilish", "Kardiolog", "Shifokor Klinika A"):
        bot.send(text)
    assert bot.send(None)          # sana o'rniga rasm yoki stiker
    for text in (day.isoformat(), "10:00"):
        bot.send(text)
    assert bot.send(None)          # ism o'rniga rasm yoki stiker
    bot.send("Ali Valiyev")
    assert "TEKSHIRING" in bot.send(contact={
        "phone_number": "998901234567", "first_name": "A", "user_id": 500})


@pytest.mark.parametrize("days,expected", [
    ("Dushanba – Shanba", 6), ("Dushanba-Juma", 5), ("Dushanba—Yakshanba", 7),
    ("noma'lum", 0), (None, 0)])
def test_working_days(days, expected):
    from handlers.appointments import get_working_weekdays
    assert len(get_working_weekdays(days)) == expected


@pytest.mark.parametrize("hours,expected", [
    ("09:00 – 16:00", 14), ("09:00-15:00", 12), ("09:00 16:00", 14), ("xato", 0), (None, 0)])
def test_working_hours(hours, expected):
    from handlers.appointments import generate_time_slots
    assert len(generate_time_slots(hours)) == expected


def test_ai_context_for_every_section(db):
    from services.clinic_ai_context import ALLOWED_SECTIONS, get_clinic_ai_context
    for section in ALLOWED_SECTIONS:
        assert "Klinika B" not in get_clinic_ai_context(1, section)


def test_one_broken_token_does_not_stop_other_bots(db):
    from repositories.clinic_settings_repository import (
        get_active_clinic_bots, save_clinic_bot_token)
    save_clinic_bot_token(1, "1:" + "A" * 35, "a_bot")
    save_clinic_bot_token(2, "2:" + "B" * 35, "b_bot")
    db.execute("UPDATE clinic_bot_settings SET bot_token_encrypted='buzilgan' WHERE clinic_id=1")
    assert [b["clinic_id"] for b in get_active_clinic_bots()] == [2]


def test_language_is_saved_per_clinic(db):
    from services.language_service import get_language, set_language
    set_language(1, 5, "ru")
    assert get_language(1, 5) == "ru" and get_language(2, 5) == "uz"
    with pytest.raises(ValueError):
        set_language(1, 5, "en")


def test_clinic4_shows_doctors_with_unlisted_specialty(chat, db):
    db.execute("INSERT INTO clinics (id, name) VALUES (4, 'Klinika D')")
    db.execute("INSERT INTO specialties (clinic_id, name) VALUES (4, 'Xirurg')")
    db.execute("INSERT INTO doctors (clinic_id, full_name, specialty) "
               "VALUES (4, 'Shifokor D', 'Androlog')")
    bot = chat(4)
    bot.send("👨‍⚕️ Shifokorlar")
    assert {"Xirurg", "Androlog"} <= set(bot.buttons())
    assert "Shifokor D" in bot.send("Androlog")


def test_patient_sees_confirmed_status(chat, db):
    bot = chat(1)
    book(bot)
    assert "Tasdiq kutilmoqda" in bot.send("📋 Mening qabullarim")
    db.execute("UPDATE appointments SET status='confirmed'")
    assert "Tasdiqlangan" in bot.send("📋 Mening qabullarim")
    db.execute("UPDATE appointments SET status='completed'")
    assert "mavjud emas" in bot.send("📋 Mening qabullarim")
