"""Loglar, harakatlar jurnali, xatolar, backup va demo."""
import logging

import psycopg
import pytest

import database


def read_log(name):
    from logging_setup import LOG_DIR
    return (LOG_DIR / f"{name}.log").read_text(encoding="utf-8")


def test_admin_actions_are_logged_without_form_data(login, db):
    client = login("admin_a")
    client.post("/patients/add", data={"full_name": "Maxfiy Ism", "phone": "+998907654321"})
    client.post("/login", data={"username": "yozilmasin", "password": "notogri"})
    log = read_log("audit")
    assert "KIRDI admin_id=" in log and "KIRISH RAD ETILDI" in log
    assert "login=admin_a klinika=1 /patients/add natija=303" in log
    for secret in ("Maxfiy Ism", "+998907654321", "yozilmasin", "notogri"):
        assert secret not in log


def test_log_hides_tokens_and_row_details():
    from logging_setup import SafeFormatter
    token = "123456789:" + "A" * 35
    text = SafeFormatter("%(message)s").format(logging.makeLogRecord(
        {"msg": f"url/bot{token}/x\nDETAIL:  Key (phone)=(998901234567)"}))
    assert token not in text and "998901234567" not in text


def test_unexpected_panel_error_shows_code_only(login, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("ichki sir")
    monkeypatch.setattr("routers.doctors.get_all_doctors", broken)
    response = login("admin_a").get("/doctors")
    assert response.status_code == 500
    assert "Xato raqami" in response.text and "ichki sir" not in response.text


def test_database_down_page(login, monkeypatch):
    def broken(*args, **kwargs):
        raise psycopg.OperationalError("server manzili")
    client = login("admin_a")
    monkeypatch.setattr("routers.doctors.get_all_doctors", broken)
    response = client.get("/doctors")
    assert response.status_code == 503 and "server manzili" not in response.text
    monkeypatch.setattr("web_app.get_admin_by_id", broken)
    assert client.get("/doctors").status_code == 503


def test_bot_answers_when_handler_breaks(chat, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("ichki sir")
    monkeypatch.setattr("handlers.clinic_info.get_clinic_data", broken)
    bot = chat(1)
    answer = bot.send("📍 Klinika haqida")
    assert "Xatolik yuz berdi" in answer and "ichki sir" not in answer
    assert "Klinika A" in bot.send("/start")


def drop(name):
    assert name.endswith("_test") and name != database.DB_NAME
    with connect("postgres") as connection:
        connection.execute(f'DROP DATABASE IF EXISTS "{name}"')


def connect(name):
    return psycopg.connect(host=database.DB_HOST, port=database.DB_PORT, dbname=name,
                           user=database.DB_USER, password=database.DB_PASSWORD, autocommit=True)


def test_backup_can_be_restored(db, monkeypatch, tmp_path):
    import backup
    monkeypatch.setenv("BACKUP_DIR", str(tmp_path))
    monkeypatch.setattr(backup, "KEEP", 2)
    foreign = tmp_path / "boshqa_fayl.dump"
    foreign.write_text("x")
    for day in (1, 2, 3):
        (tmp_path / f"{database.DB_NAME}_2020010{day}_000000.dump").write_text("eski")
    file = backup.create_backup()
    assert foreign.exists() and len(list(tmp_path.iterdir())) == 3 and file.exists()

    copy = database.DB_NAME.replace("_test", "_restored_test")
    drop(copy)
    try:
        backup.restore_backup(file, copy)
        with connect(copy) as restored:
            for table in ("clinics", "doctors", "admin_users"):
                query = f"SELECT * FROM {table} ORDER BY id"
                assert restored.execute(query).fetchall() == db.execute(query).fetchall()
        with pytest.raises(SystemExit):
            backup.restore_backup(file, copy)       # mavjud baza ustiga yozilmaydi
    finally:
        drop(copy)


def test_demo_database(db, monkeypatch):
    import demo
    from security import hash_token
    name = database.DB_NAME.replace("_test", "_demo_test")
    drop(name)
    try:
        assert demo.create_demo_database(name) is True
        assert demo.create_demo_database(name) is False
        with connect(name) as connection:
            assert connection.execute("SELECT count(*) FROM doctors").fetchone()[0] == 4
            assert connection.execute("SELECT id FROM clinics").fetchall() == [(1,)]
            assert connection.execute("SELECT bot_token_encrypted FROM clinic_bot_settings"
                                      ).fetchone()[0] is None
    finally:
        drop(name)
    db.execute("UPDATE clinic_bot_settings SET bot_token_hash=%s WHERE clinic_id=1",
               (hash_token("klinika"),))
    assert demo.is_clinic_token("klinika", database.DB_NAME)
    assert not demo.is_clinic_token("yangi", database.DB_NAME)


def test_payment_rules(db):
    from datetime import date, time
    from decimal import Decimal
    from repositories.appointment_repository import create_appointment
    from repositories.payment_repository import PaymentError, confirm_payment, start_payment
    from services.payments import pay

    def refused(code, function, *args):
        with pytest.raises(PaymentError) as error:
            function(*args)
        assert error.value.code == code

    doctor = db.execute("SELECT id FROM doctors WHERE clinic_id=1").fetchone()[0]
    first, second = (create_appointment(1, doctor, 5, "Ali", "1", date.today(), time(hour), 1000)[0]
                     for hour in (10, 11))
    refused("not_found", start_payment, first, 6, 1, "demo")        # boshqa bemor
    refused("not_found", start_payment, first, 5, 2, "demo")        # boshqa klinika
    refused("unavailable", pay, "demo", first, 5, 2)
    refused("unavailable", pay, "click", first, 5, 1)               # ulanmagan provayder

    payment = start_payment(first, 5, 1, "click")
    status = "SELECT payment_status FROM appointments WHERE id=%s"
    assert db.execute(status, (first,)).fetchone()[0] == "unpaid"   # boshlash to'lov emas
    number, price = payment["payment_id"], Decimal(1000)
    refused("wrong_amount", confirm_payment, number, "click", Decimal(1), "T1")
    refused("wrong_method", confirm_payment, number, "payme", price, "T1")
    refused("no_transaction", confirm_payment, number, "click", price, "")
    assert confirm_payment(number, "click", price, "T1") is True
    assert confirm_payment(number, "click", price, "T1") is False   # takroriy xabar
    refused("already_paid", confirm_payment, number, "click", price, "T2")
    assert db.execute(status, (first,)).fetchone()[0] == "paid"
    assert start_payment(first, 5, 1, "click")["already_paid"]

    number = start_payment(second, 5, 1, "click")["payment_id"]
    db.execute("UPDATE appointments SET status='cancelled' WHERE id=%s", (second,))
    refused("cancelled", confirm_payment, number, "click", price, "T3")


def test_dashboard_counts_own_clinic(login, db):
    from datetime import date
    from repositories.dashboard_repository import get_dashboard_stats
    db.execute("INSERT INTO patients (clinic_id, full_name) VALUES (1, 'a'), (2, 'b'), (2, 'c')")
    assert get_dashboard_stats(date.today(), 1)["patients"] == 1
    assert get_dashboard_stats(date.today())["patients"] == 3
    assert "Ulangan botlar" in login("platform").get("/").text
    page = login("admin_a").get("/")
    assert page.status_code == 200 and "Ulangan botlar" not in page.text


def test_unreadable_schedule_is_rejected(login, db):
    client = login("admin_a")
    form = {"full_name": "X", "specialty": "X", "experience": 1, "phone": "1",
            "working_days": "har kuni", "working_hours": "09:00-10:00", "consultation_price": 1}
    assert "Ish kunlari" in client.post("/doctors/add", data=form).text
    form.update(working_days="Dushanba – Juma", working_hours="ertalab")
    assert "Ish vaqti" in client.post("/doctors/add", data=form).text
    assert db.execute("SELECT count(*) FROM doctors WHERE clinic_id=1").fetchone()[0] == 1


def test_migrations_and_restricted_user(db):
    import psycopg
    import migrate

    assert migrate.pending_migrations(db) == []
    assert migrate.apply_migrations(db) == []      # ikkinchi marta hech narsa qilmaydi
    with pytest.raises(SystemExit):
        migrate.main(["apply", "boshqa_baza"])

    doctor_b = db.execute("SELECT id FROM doctors WHERE clinic_id=2").fetchone()[0]
    insert = ("INSERT INTO appointments (clinic_id, doctor_id, patient_telegram_id, patient_name, "
              "appointment_date, appointment_time, consultation_price, status) "
              "VALUES (%s, %s, 1, 'x', CURRENT_DATE, '10:00', 1, %s)")
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        db.execute(insert, (1, doctor_b, "pending"))
    with pytest.raises(psycopg.errors.CheckViolation):
        db.execute(insert, (2, doctor_b, "nomalum"))

    # Rol faqat shu tranzaksiyada yashaydi, oxirida bekor qilinadi.
    with db.transaction(force_rollback=True):
        script = migrate.FOLDER.parents[1] / "deploy" / "restricted_user.sql"
        role = f"clinicbot_app_{db.info.backend_pid}"
        db.execute(script.read_text(encoding="utf-8").replace("clinicbot_app", role))
        db.execute(f"SET LOCAL ROLE {role}")
        db.execute(insert, (2, doctor_b, "pending"))
        assert db.execute("DELETE FROM appointments").rowcount == 1
        for forbidden in ("DROP TABLE payments", "ALTER TABLE doctors ADD x int",
                          "CREATE TABLE x (y int)", "DELETE FROM schema_migrations"):
            with pytest.raises(psycopg.errors.InsufficientPrivilege), db.transaction():
                db.execute(forbidden)
