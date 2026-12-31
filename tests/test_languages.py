"""Uch til, sanani tugma bilan tanlash va klinika bo'yicha qabulni yoqish."""
import re
from datetime import date, timedelta

import pytest

from locales import ru, uz, uz_cyrl

LANGUAGE_NAMES = {"uz_cyrl": "🇺🇿 Ўзбекча", "ru": "🇷🇺 Русский"}


def placeholders(text):
    return sorted(re.findall(r"{(\w+)}", text))


@pytest.mark.parametrize("locale", [uz_cyrl, ru])
def test_every_text_is_translated(locale):
    assert set(locale.TEXTS) == set(uz.TEXTS)
    for key, text in uz.TEXTS.items():
        assert placeholders(locale.TEXTS[key]) == placeholders(text), key
    assert len(locale.MONTHS) == 12 and len(locale.WEEKDAYS) == 7


@pytest.mark.parametrize("language", ["uz_cyrl", "ru"])
def test_complaints_are_translated(language):
    from handlers.doctors import specialties
    from services.complaints import COMPLAINTS
    assert {k: len(v["complaints"]) for k, v in specialties.items()} == {
        k: len(v) for k, v in COMPLAINTS[language].items()}


def fill_clinic(db):
    """Klinika ma'lumoti ataylab lotin harfisiz: qolgani bot matni bo'ladi."""
    db.execute("UPDATE clinics SET name='7', address='7', landmark='7'")
    db.execute("UPDATE doctors SET full_name='77' WHERE clinic_id=1")
    for table in ("diagnostics", "laboratory", "treatment", "operations"):
        db.execute(f"INSERT INTO {table} (clinic_id, name, category, price) "
                   f"VALUES (1, '5', '6', 1000)")
    patient = db.execute("INSERT INTO patients (clinic_id, full_name, phone, telegram_id) "
                         "VALUES (1, '8', '998901234567', 500) RETURNING id").fetchone()[0]
    db.execute("INSERT INTO patient_results (clinic_id, patient_id, test_name, result_text) "
               "VALUES (1, %s, '9', '9')", (patient,))


@pytest.mark.parametrize("language", ["uz_cyrl", "ru"])
def test_whole_bot_speaks_chosen_language(chat, db, language):
    """Barcha bo'limlar va qabul: javob ham, tugmalar ham tanlangan tilda."""
    fill_clinic(db)
    texts = {"uz_cyrl": uz_cyrl, "ru": ru}[language].TEXTS
    bot = chat(1)
    bot.send("/start")
    bot.send(uz.TEXTS["language"])
    seen = []

    def press(text):
        answer = bot.send(text)
        assert answer, text
        seen.append(answer + "\n" + "\n".join(bot.buttons()))
        return answer

    def press_button(position=0):
        return press(bot.buttons()[position])

    press(LANGUAGE_NAMES[language])
    press("/start")
    press(texts["doctors"])
    press({"uz_cyrl": "Кардиолог", "ru": "Кардиолог"}[language])
    for section in ("diagnostics", "laboratory", "treatment", "operations"):
        press(texts[section])
        press_button()
        if section in ("laboratory", "operations"):
            press_button()
    press(texts["patient_results"])
    press("🧪 9")
    press(texts["results_history"])
    press(texts["clinic_info"])
    for key in ("clinic_address", "working_hours", "contact", "clinic_services", "back_main"):
        press(texts[key])

    press(texts["appointment"])
    press_button()                       # mutaxassislik
    press_button()                       # shifokor
    press_button(1)                      # ertangi kun
    press_button()                       # vaqt
    press("Али")
    press("+998901234567")
    press(texts["booking_confirm"])
    press_button()                       # demo to'lov
    press(texts["my_appointments"])
    press_button()                       # bekor qilish
    assert db.execute("SELECT status, payment_status FROM appointments").fetchall() == [
        ("cancelled", "paid")]

    allowed = {"AI", "ID", "Telegram", "Google", "Maps", "Yandex"}
    latin = set(re.findall(r"[A-Za-z]{2,}", "\n".join(seen))) - allowed
    assert not latin


def test_language_belongs_to_patient_and_clinic(chat, db):
    first = chat(1, user_id=1)
    first.send(LANGUAGE_NAMES["ru"])
    assert ru.TEXTS["doctors"] in first.buttons()
    for other in (chat(1, user_id=2), chat(2, user_id=1)):
        other.send("/start")
        assert uz.TEXTS["doctors"] in other.buttons()


def test_language_button_leaves_booking(chat, db):
    bot = chat(1)
    bot.send(uz.TEXTS["appointment"])
    bot.send(uz.TEXTS["language"])
    bot.send(LANGUAGE_NAMES["ru"])
    assert "ВРАЧ" in bot.send(ru.TEXTS["doctors"]).upper()


def open_days(bot):
    bot.send(uz.TEXTS["appointment"])
    bot.send("Kardiolog")
    bot.send("Shifokor Klinika A")
    return bot.buttons()[:-1]


def test_only_working_days_are_offered(chat, db):
    db.execute("UPDATE doctors SET working_days='Dushanba, Chorshanba'")
    days = open_days(chat(1))
    assert len(days) >= 8
    assert {day.split(", ")[1] for day in days} == {"dushanba", "chorshanba"}


def test_full_day_is_not_offered(chat, db):
    db.execute("UPDATE doctors SET working_hours='09:00-09:30'")
    doctor = db.execute("SELECT id FROM doctors WHERE clinic_id=1").fetchone()[0]
    from services.translation_service import format_date
    tomorrow = date.today() + timedelta(days=1)
    label = format_date(tomorrow, "uz")
    bot = chat(1)
    assert label in open_days(bot)
    db.execute("INSERT INTO appointments (clinic_id, doctor_id, patient_telegram_id, patient_name, "
               "patient_phone, appointment_date, appointment_time, queue_number, consultation_price) "
               "VALUES (1, %s, 9, 'X', '1', %s, '09:00', 1, 1)", (doctor, tomorrow))
    # Tugma ekranda turganda kun band bo'lib qoldi: yangi kunlar chiqadi.
    assert "bo'sh vaqt yo'q" in bot.send(label)
    assert label not in bot.buttons() and len(bot.buttons()) > 1
    assert label not in open_days(bot)


def test_doctor_without_schedule(chat, db):
    db.execute("UPDATE doctors SET working_days=NULL, working_hours=NULL")
    bot = chat(1)
    assert open_days(bot) and uz.TEXTS["doctors"] in bot.buttons()


def test_booking_disabled_clinic(chat, db):
    bot = chat(2)
    bot.send("/start")
    assert uz.TEXTS["appointment"] not in bot.buttons()
    assert "yoqilmagan" in bot.send(uz.TEXTS["appointment"])


def test_booking_in_second_clinic_has_no_demo_payment(chat, db):
    db.execute("""UPDATE clinic_bot_settings SET
        enabled_buttons='["appointments"]', button_order='["appointments"]' WHERE clinic_id=2""")
    bot = chat(2)
    for text in (uz.TEXTS["appointment"], "Kardiolog", "Shifokor Klinika B"):
        bot.send(text)
    bot.send(bot.buttons()[1])
    for text in ("10:00", "Ali Valiyev", "+998901234567"):
        bot.send(text)
    assert "emo" not in bot.send(uz.TEXTS["booking_confirm"])
    appointment, clinic = db.execute("SELECT id, clinic_id FROM appointments").fetchone()
    assert clinic == 2
    bot.send(f"{uz.TEXTS['demo_payment_prefix']}{appointment}")
    assert db.execute("SELECT payment_status FROM appointments").fetchone()[0] == "unpaid"


def test_booking_switched_off_before_confirm(chat, db):
    bot = chat(1)
    open_days(bot)
    bot.send(bot.buttons()[1])
    for text in ("10:00", "Ali Valiyev", "+998901234567"):
        bot.send(text)
    db.execute("""UPDATE clinic_bot_settings SET
        enabled_buttons='[]', button_order='["appointments"]' WHERE clinic_id=1""")
    assert "yoqilmagan" in bot.send(uz.TEXTS["booking_confirm"])
    assert db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 0
