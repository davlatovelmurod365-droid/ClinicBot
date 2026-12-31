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
