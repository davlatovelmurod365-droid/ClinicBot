"""Admin panel: login, rollar, klinikalar izolyatsiyasi va xavfsizlik."""
import pytest

SECTIONS = ["/", "/doctors", "/specialties", "/diagnostics", "/laboratory",
            "/treatment", "/operations", "/patients", "/patient-results"]
ADD_PAGES = [p + "/add" for p in SECTIONS[1:]]
SECTIONS.append("/appointments")


@pytest.mark.parametrize("user", ["platform", "admin_a"])
def test_pages_open(login, user):
    client = login(user)
    extra = ["/clinics", "/clinics/add", "/clinics/1/edit", "/admins",
             "/admins/add"] if user == "platform" else []
    for page in SECTIONS + ADD_PAGES + extra + ["/clinic-settings"]:
        assert client.get(page).status_code == 200, page


def test_login_logout(login, db):
    from fastapi.testclient import TestClient
    from web_app import app
    anonymous = TestClient(app, follow_redirects=False)
    assert anonymous.get("/patients").headers["location"] == "/login"
    client = login("admin_a")
    client.post("/logout")
    assert client.get("/patients").status_code == 303


def test_wrong_password(db):
    from fastapi.testclient import TestClient
    from web_app import app
    client = TestClient(app, headers={"Origin": "http://testserver"})
    response = client.post(
        "/login", data={"username": "admin_a", "password": "xato"})
    assert response.status_code == 401


def test_disabled_admin_is_logged_out(login, db):
    client = login("admin_a")
    db.execute("UPDATE admin_users SET is_active = FALSE WHERE username='admin_a'")
    assert client.get("/doctors").headers["location"] == "/login"


def test_clinic_admin_cannot_open_platform_pages(login):
    client = login("admin_a")
    for page in ("/clinics", "/admins", "/clinics/2/edit"):
        assert client.get(page).status_code == 403
    assert client.post("/clinics/2/delete").status_code == 403


SERVICE = {"name": "Zyozuv", "category": "K", "description": "D",
           "price": "1000", "duration": "30", "preparation": "P"}
DOCTOR = {"full_name": "Zyozuv", "specialty": "Kardiolog", "experience": "3",
          "phone": "1", "working_days": "Dushanba-Juma",
          "working_hours": "09:00-15:00", "consultation_price": "50000"}


@pytest.mark.parametrize("table,edit,delete,form,column", [
    ("doctors", "/doctors/{}/edit", "/doctors/{}/delete", DOCTOR, "full_name"),
    ("specialties", "/specialties/{}/edit", "/specialties/{}/delete", {"name": "Zyozuv"}, "name"),
    ("diagnostics", "/diagnostics/{}/edit", "/diagnostics/{}/delete", SERVICE, "name"),
    ("laboratory", "/laboratory/edit/{}", "/laboratory/delete/{}", SERVICE, "name"),
    ("treatment", "/treatment/edit/{}", "/treatment/delete/{}", SERVICE, "name"),
    ("operations", "/operations/edit/{}", "/operations/delete/{}", SERVICE, "name"),
    ("patients", "/patients/edit/{}", "/patients/delete/{}", {"full_name": "Zyozuv"}, "full_name"),
])
def test_crud_and_isolation(login, db, table, edit, delete, form, column):
    """B klinika admini A klinika yozuvini ko'rmaydi, o'zgartirmaydi, o'chirmaydi."""
    db.execute(f"DELETE FROM {table}")
    admin_a, admin_b = login("admin_a"), login("admin_b")
    # clinic_id=2 qalbaki yuborilsa ham yozuv A klinikaga tushishi kerak.
    assert admin_a.post(f"/{table}/add", data={**form, "clinic_id": "2"}).status_code == 303
    row_id, clinic_id = db.execute(f"SELECT id, clinic_id FROM {table}").fetchone()
    assert clinic_id == 1

    changed = {**form, column: "Buzilgan", "clinic_id": "2"}
    admin_b.get(edit.format(row_id))
    admin_b.post(edit.format(row_id), data=changed)
    admin_b.post(delete.format(row_id))
    assert db.execute(f"SELECT {column}, clinic_id FROM {table}").fetchone() == ("Zyozuv", 1)
    assert "Zyozuv" not in admin_b.get(f"/{table}").text

    assert admin_a.post(edit.format(row_id), data={**form, column: "Tahrir"}).status_code == 303
    assert db.execute(f"SELECT {column} FROM {table}").fetchone()[0] == "Tahrir"
    assert admin_a.post(delete.format(row_id)).status_code == 303
    assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0


def test_result_for_foreign_patient_is_rejected(login, db):
    patient = db.execute("INSERT INTO patients (clinic_id, full_name) "
                         "VALUES (1, 'X') RETURNING id").fetchone()[0]
    response = login("admin_b").post("/patient-results/add", data={
        "patient_id": patient, "test_name": "T", "result_text": "R"})
    assert response.status_code == 400
    assert db.execute("SELECT count(*) FROM patient_results").fetchone()[0] == 0


def test_platform_edit_keeps_map_data(login, db):
    login("platform").post("/clinics/1/edit", data={
        "name": "Yangi nom", "phone": "1", "address": "A", "working_hours": "9"})
    row = db.execute("SELECT name, landmark, google_maps_url, latitude "
                     "FROM clinics WHERE id=1").fetchone()
    assert row == ("Yangi nom", "Metro", "https://maps.example/x", 41.3)


@pytest.mark.parametrize("path,form", [
    ("/doctors/add", DOCTOR), ("/specialties/add", {"name": "Zyozuv"}),
    ("/diagnostics/add", SERVICE)])
def test_platform_admin_chooses_clinic(login, db, path, form):
    client = login("platform")
    table = path.split("/")[1]
    assert client.post(path, data=form).status_code == 400
    assert client.post(path, data={**form, "clinic_id": "2"}).status_code == 303
    assert db.execute(f"SELECT clinic_id FROM {table} ORDER BY id DESC").fetchone()[0] == 2
    assert 'name="clinic_id"' in client.get(path).text


def test_doctor_with_appointment_cannot_be_deleted(login, db):
    db.execute("INSERT INTO appointments (clinic_id, doctor_id, patient_telegram_id, "
               "patient_name, appointment_date, appointment_time, consultation_price) "
               "SELECT 1, id, 5, 'X', CURRENT_DATE, '10:00', 1 FROM doctors WHERE clinic_id=1")
    doctor = db.execute("SELECT id FROM doctors WHERE clinic_id=1").fetchone()[0]
    assert login("admin_a").post(f"/doctors/{doctor}/delete").status_code == 409


def test_clinic_with_patients_cannot_be_deleted(login, db):
    db.execute("DELETE FROM admin_users WHERE clinic_id=2")
    db.execute("DELETE FROM doctors WHERE clinic_id=2")
    db.execute("DELETE FROM specialties WHERE clinic_id=2")
    db.execute("INSERT INTO patients (clinic_id, full_name) VALUES (2, 'X')")
    assert login("platform").post("/clinics/2/delete").status_code == 409
    assert db.execute("SELECT count(*) FROM patients").fetchone()[0] == 1


def test_bad_date_is_not_a_server_error(login):
    response = login("admin_a").post(
        "/patients/add", data={"full_name": "X Y", "birth_date": "xato"})
    assert response.status_code == 400


def test_cross_site_post_is_blocked(login, db):
    client = login("admin_a")
    doctor = db.execute("SELECT id FROM doctors WHERE clinic_id=1").fetchone()[0]
    for origin in ("https://evil.example", "null"):
        response = client.post(f"/doctors/{doctor}/delete", headers={"Origin": origin})
        assert response.status_code == 403
    assert db.execute("SELECT count(*) FROM doctors WHERE clinic_id=1").fetchone()[0] == 1


def test_login_rate_limit(db):
    from fastapi.testclient import TestClient
    from web_app import app
    client = TestClient(app, headers={"Origin": "http://testserver"})
    codes = [client.post("/login", data={"username": "nishon", "password": "x"}).status_code
             for _ in range(7)]
    assert codes[0] == 401 and codes[-1] == 429


def test_docs_are_not_public_and_headers_set(db):
    from fastapi.testclient import TestClient
    from web_app import app
    client = TestClient(app, follow_redirects=False)
    assert client.get("/docs").status_code != 200
    assert client.get("/openapi.json").status_code != 200
    assert client.get("/login").headers["x-frame-options"] == "DENY"


def test_xss_is_escaped(login):
    client = login("admin_a")
    client.post("/patients/add", data={"full_name": "<script>alert(1)</script>"})
    assert "<script>alert(1)" not in client.get("/patients").text


def test_last_platform_admin_is_protected(login, db):
    admin = db.execute("SELECT id FROM admin_users WHERE username='platform'").fetchone()[0]
    login("platform").post(f"/admins/{admin}/delete")
    assert db.execute("SELECT count(*) FROM admin_users WHERE username='platform'").fetchone()[0] == 1


def test_patient_with_results_cannot_move_to_other_clinic(login, db):
    patient = db.execute("INSERT INTO patients (clinic_id, full_name) "
                         "VALUES (1, 'X') RETURNING id").fetchone()[0]
    client, form = login("platform"), {"full_name": "Yangi ism", "clinic_id": "2"}
    db.execute("INSERT INTO patient_results (clinic_id, patient_id, test_name, result_text) "
               "VALUES (1, %s, 'T', 'R')", (patient,))
    assert client.post(f"/patients/edit/{patient}", data=form).status_code == 409
    assert client.post(f"/patients/edit/{patient}",
                       data={**form, "clinic_id": "1"}).status_code == 303
    assert db.execute("SELECT full_name, clinic_id FROM patients").fetchone() == ("Yangi ism", 1)


def add_appointment(db, clinic_id=1, status="pending", days=1, name="Bemor A"):
    return db.execute(
        "INSERT INTO appointments (clinic_id, doctor_id, patient_telegram_id, patient_name, "
        "appointment_date, appointment_time, consultation_price, status, queue_number) "
        "SELECT %s, id, 5, %s, CURRENT_DATE + %s::int, '10:00', 1000, %s, 1 FROM doctors "
        "WHERE clinic_id = %s RETURNING id", (clinic_id, name, days, status, clinic_id)).fetchone()[0]


def status_of(db, appointment):
    return db.execute("SELECT status FROM appointments WHERE id=%s", (appointment,)).fetchone()[0]


def test_appointment_status_flow(login, db):
    client, appointment = login("admin_a"), add_appointment(db)
    url = f"/appointments/{appointment}/status"
    # Tasdiqlanmagan qabulni yakunlab bo'lmaydi
    assert client.post(url, data={"new_status": "completed"}).status_code == 409
    response = client.post(url, data={"new_status": "confirmed", "status": "pending"})
    assert response.status_code == 303 and "status=pending" in response.headers["location"]
    assert status_of(db, appointment) == "confirmed"
    assert client.post(url, data={"new_status": "completed"}).status_code == 303
    # Yakunlangan qabul boshqa o'zgarmaydi, noma'lum holat qabul qilinmaydi
    for status in ("cancelled", "pending", "xato"):
        assert client.post(url, data={"new_status": status}).status_code == 409
    assert status_of(db, appointment) == "completed"


def test_appointments_are_isolated(login, db):
    appointment, other = add_appointment(db), login("admin_b")
    assert "Bemor A" in login("admin_a").get("/appointments").text
    assert "Bemor A" not in other.get("/appointments?clinic_filter=1&period=all").text
    response = other.post(f"/appointments/{appointment}/status", data={"new_status": "cancelled"})
    assert response.status_code == 409 and status_of(db, appointment) == "pending"


def test_home_shows_only_own_queue_of_today(login, db):
    add_appointment(db, days=0, status="cancelled", name="Bekorqilingan")
    db.execute("UPDATE appointments SET queue_number = 99")
    add_appointment(db, days=0, name="Bugungi")
    add_appointment(db, days=1, name="Ertangi")
    page = login("admin_a").get("/").text
    assert "Bugungi</strong>" in page
    assert "Bekorqilingan" not in page and "Ertangi" not in page
    assert "Bugungi</strong>" not in login("admin_b").get("/").text


def test_appointment_filters(login, db):
    add_appointment(db, name="Ertangi")
    add_appointment(db, clinic_id=2, days=-3, status="completed", name="Otgan")
    client = login("platform")
    for query, expected in (
        ("", {"Ertangi"}), ("?period=past", {"Otgan"}), ("?period=today", set()),
        ("?period=all&status=&clinic_filter=", {"Ertangi", "Otgan"}),
        ("?period=all&status=completed", {"Otgan"}),
        ("?period=all&clinic_filter=1", {"Ertangi"}),
        ("?period=x&status=x&clinic_filter=x", {"Ertangi"}),
    ):
        page = client.get("/appointments" + query)
        assert page.status_code == 200
        assert {n for n in ("Ertangi", "Otgan") if n in page.text} == expected, query


def test_cancelled_slot_becomes_free(login, db):
    from handlers.appointments import get_free_slots
    from datetime import date, timedelta
    appointment, day = add_appointment(db), date.today() + timedelta(days=1)
    doctor = db.execute("SELECT id FROM doctors WHERE clinic_id=1").fetchone()[0]
    schedule = (1, doctor, "Dushanba – Yakshanba", "09:00 – 17:00", day, day)
    assert "10:00" not in get_free_slots(*schedule)[day]
    login("admin_a").post(f"/appointments/{appointment}/status", data={"new_status": "cancelled"})
    assert "10:00" in get_free_slots(*schedule)[day]


def test_patients_all_clinics_filter(login):
    """"Barcha klinikalar" tanlanganda forma bo'sh qiymat yuboradi."""
    client = login("platform")
    assert client.get("/patients?q=&clinic_filter=").status_code == 200
    assert client.get("/patients?q=&clinic_filter=1").status_code == 200
    assert client.get("/patients?clinic_filter=999").status_code == 400


def test_booking_switch_per_clinic(login, db):
    """Sozlama saqlanmaguncha eski holat, keyin klinika tanlovi ishlaydi."""
    from services.features import appointments_enabled
    assert appointments_enabled(1) and not appointments_enabled(2)

    admin_b = login("admin_b")
    menu = {"clinic_id": 2, "enabled_buttons": ["doctors"]}
    admin_b.post("/clinic-settings/menu-update", data=menu)
    assert not appointments_enabled(2)

    menu["enabled_buttons"] = ["doctors", "appointments"]
    admin_b.post("/clinic-settings/menu-update", data=menu)
    assert appointments_enabled(2) and appointments_enabled(1)
    page = " ".join(admin_b.get("/clinic-settings").text.split())
    assert 'value="appointments" checked' in page

    login("admin_a").post("/clinic-settings/menu-update",
                          data={"clinic_id": 1, "enabled_buttons": ["doctors"]})
    assert not appointments_enabled(1) and appointments_enabled(2)


def test_clinic_admin_cannot_switch_other_clinic(login, db):
    from services.features import appointments_enabled
    login("admin_a").post("/clinic-settings/menu-update",
                          data={"clinic_id": 2, "enabled_buttons": ["appointments"]})
    assert not appointments_enabled(2)


def test_pages_share_one_style(login):
    client = login("platform")
    for path in ("/admins", "/admins/add", "/clinics", "/laboratory", "/patients/add"):
        page = client.get(path).text
        # Har bir sahifada umumiy menyu bor, sahifaning o'z ranglari yo'q
        assert 'class="sidebar"' in page and "style=" not in page and "<style" not in page, path
