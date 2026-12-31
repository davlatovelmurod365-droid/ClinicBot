"""Bir klinika ma'lumoti boshqa klinikada ko'rinmasligi va o'zgarmasligi."""
from datetime import date, time, timedelta

import pytest

SECRET = "BKLINIKASIRI"
SERVICES = ("diagnostics", "laboratory", "treatment", "operations")
PAGES = ("/", "/doctors", "/specialties", "/patients", "/patients?q=BKLINIKA&clinic_filter=2",
         "/patient-results", "/patient-results/add", "/appointments?period=all&clinic_filter=2",
         "/clinic-settings", *(f"/{name}" for name in SERVICES))

# Har bir bo'limning tahrirlash va o'chirish manzillari
ROUTES = {
    "doctors": ("/doctors/{}/edit", "/doctors/{}/delete"),
    "specialties": ("/specialties/{}/edit", "/specialties/{}/delete"),
    "diagnostics": ("/diagnostics/{}/edit", "/diagnostics/{}/delete"),
    "laboratory": ("/laboratory/edit/{}", "/laboratory/delete/{}"),
    "treatment": ("/treatment/edit/{}", "/treatment/delete/{}"),
    "operations": ("/operations/edit/{}", "/operations/delete/{}"),
    "patients": ("/patients/edit/{}", "/patients/delete/{}"),
    "patient_results": ("/patient-results/edit/{}", "/patient-results/delete/{}"),
}


def insert(db, table, **values):
    columns = ", ".join(values)
    marks = ", ".join(["%s"] * len(values))
    return db.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks}) RETURNING id",
                      tuple(values.values())).fetchone()[0]


@pytest.fixture
def foreign(db):
    """2-klinikaning har bir jadvalida SECRET so'zli bittadan yozuv."""
    db.execute("UPDATE clinics SET name=%s, address=%s, landmark=%s WHERE id=2", (SECRET,) * 3)
    db.execute("DELETE FROM doctors WHERE clinic_id=2")
    db.execute("DELETE FROM specialties WHERE clinic_id=2")
    ids = {
        "doctors": insert(db, "doctors", clinic_id=2, full_name=SECRET, specialty=SECRET,
                          working_days="Dushanba – Yakshanba", working_hours="09:00 – 17:00",
                          consultation_price=1),
        "specialties": insert(db, "specialties", clinic_id=2, name=SECRET),
        "patients": insert(db, "patients", clinic_id=2, full_name=SECRET, phone="+998901112233",
                           telegram_id=500),
    }
    for table in SERVICES:
        ids[table] = insert(db, table, clinic_id=2, name=SECRET, category=SECRET, price=1)
    ids["patient_results"] = insert(db, "patient_results", clinic_id=2, patient_id=ids["patients"],
                                    test_name=SECRET, result_text=SECRET)
    ids["appointments"] = insert(
        db, "appointments", clinic_id=2, doctor_id=ids["doctors"], patient_telegram_id=500,
        patient_name=SECRET, patient_phone="1", appointment_date=date.today() + timedelta(days=1),
        appointment_time=time(10), queue_number=1, consultation_price=1)
    return ids


def snapshot(db, ids):
    return {table: db.execute(f"SELECT * FROM {table} WHERE id=%s", (row_id,)).fetchone()
            for table, row_id in ids.items()}


def test_panel_pages_hide_other_clinic(login, db, foreign):
    admin_a, admin_b = login("admin_a"), login("admin_b")
    for page in PAGES:
        response = admin_a.get(page)
        assert response.status_code == 200 and SECRET not in response.text, page
        # Tekshiruvning o'zi ishlayotganini isbotlaydi: egasi ko'radi.
        if page not in ("/",):
            assert SECRET in admin_b.get(page).text, page


def test_panel_cannot_open_change_or_delete_other_clinic(login, db, foreign):
    client = login("admin_a")
    form = {"full_name": "X", "name": "X", "specialty": "X", "experience": 1, "phone": "1",
            "working_days": "Juma", "working_hours": "09:00-10:00", "consultation_price": 1, "category": "X",
            "price": 1, "description": "X", "duration": "X", "preparation": "X",
            "clinic_id": 1, "patient_id": foreign["patients"],
            "test_name": "X", "result_text": "X"}
    before = snapshot(db, foreign)
    for table, (edit, delete) in ROUTES.items():
        row_id = foreign[table]
        assert SECRET not in client.get(edit.format(row_id)).text, table
        assert client.post(edit.format(row_id), data=form).status_code in (303, 404), table
        client.post(delete.format(row_id))
    client.post(f"/appointments/{foreign['appointments']}/status", data={"new_status": "cancelled"})
    client.post("/patient-results/add", data={**form, "clinic_id": 2})
    client.post("/clinic-settings/update", data={"name": "Yangi nom", "clinic_id": 2})
    assert snapshot(db, foreign) == before
    assert db.execute("SELECT count(*) FROM patient_results").fetchone()[0] == 1
    assert db.execute("SELECT name FROM clinics WHERE id=2").fetchone()[0] == SECRET


def test_new_rows_stay_in_own_clinic(login, db):
    """Clinic Admin formada boshqa klinika raqamini yuborsa ham, yozuv o'zinikida qoladi."""
    client = login("admin_a")
    form = {"full_name": "YANGI", "name": "YANGI", "specialty": "X", "experience": 1, "phone": "1",
            "working_days": "Juma", "working_hours": "09:00-10:00", "consultation_price": 1, "category": "X",
            "price": 1, "description": "X", "duration": "X", "preparation": "X", "clinic_id": 2}
    for table in ("doctors", "specialties", "patients", *SERVICES):
        assert client.post(f"/{table}/add", data=form).status_code == 303, table
        column = "full_name" if table in ("doctors", "patients") else "name"
        assert db.execute(f"SELECT clinic_id FROM {table} WHERE {column}='YANGI'").fetchall() == [
            (1,)], table


def test_platform_pages_closed_for_clinic_admin(login, foreign):
    client = login("admin_a")
    for page in ("/clinics", "/clinics/2/edit", "/admins", "/admins/add"):
        response = client.get(page)
        assert response.status_code in (303, 403) and SECRET not in response.text, page


def test_bot_hides_other_clinic(chat, db, foreign):
    """1-klinika botining hamma bo'limi va AI ma'lumoti. Bemor 2-klinikada ham bor."""
    from services.clinic_ai_context import ALLOWED_SECTIONS, get_clinic_ai_context
    owner, bot = chat(2), chat(1)
    sections = ("/start", "👨‍⚕️ Shifokorlar", "🔬 Diagnostika", "🧪 Laboratoriya", "💊 Davolash",
                "🏥 Operatsiyalar", "📄 Natijalarim", "📚 Natijalar tarixi", "📍 Klinika haqida",
                "📍 Manzil", "📋 Mening qabullarim", "📅 Qabulga yozilish")
    for text in (*sections, SECRET, f"🧪 {SECRET}", f"🩻 {foreign['diagnostics']} | {SECRET}"):
        answer = bot.send(text) + " ".join(bot.buttons())
        assert SECRET not in answer, text
    for text in sections[1:-1]:
        assert SECRET in owner.send(text) + " ".join(owner.buttons()), text
    bot.send(f"❌ Bekor qilish #{foreign['appointments']}")
    bot.send(f"💳 Demo to'lov #{foreign['appointments']}")
    assert db.execute("SELECT status, payment_status FROM appointments").fetchone() == (
        "pending", "unpaid")
    for section in ALLOWED_SECTIONS:
        assert SECRET not in get_clinic_ai_context(1, section)


def test_bot_shows_only_own_specialties(chat, db):
    """Mutaxassisliklar ro'yxati koddan emas, klinikaning o'zidan olinadi."""
    db.execute("INSERT INTO specialties (clinic_id, name) VALUES (2, 'Onkolog')")
    back = "⬅️ Bosh menyu"
    for clinic_id, expected in ((1, ["Kardiolog", back]), (2, ["Kardiolog", "Onkolog", back])):
        bot = chat(clinic_id)
        bot.send("👨‍⚕️ Shifokorlar")
        assert bot.buttons() == expected
    assert chat(1).send("Onkolog") == ""


@pytest.fixture
def mixed_result(db):
    """Bemori 2-klinikada, o'zi 1-klinikada qolgan natija."""
    patient = insert(db, "patients", clinic_id=2, full_name="Bemor", phone="1", telegram_id=500)
    return patient, insert(db, "patient_results", clinic_id=1, patient_id=patient,
                           test_name=SECRET, result_text=SECRET)


def test_mixed_result_is_hidden_from_both_clinics(login, chat, db, mixed_result):
    patient, result = mixed_result
    for username in ("admin_a", "admin_b"):
        client = login(username)
        assert SECRET not in client.get("/patient-results").text
        assert client.get(f"/patient-results/edit/{result}").status_code == 404
        assert client.post(f"/patient-results/delete/{result}").status_code == 404
    for clinic_id in (1, 2):
        bot = chat(clinic_id)
        for text in ("📄 Natijalarim", "📚 Natijalar tarixi", f"🧪 {SECRET}"):
            assert SECRET not in bot.send(text) + " ".join(bot.buttons())
    assert SECRET in login("platform").get("/patient-results").text


def test_deleting_patient_keeps_other_clinic_result(login, db, mixed_result):
    patient, _ = mixed_result
    assert login("admin_b").post(f"/patients/delete/{patient}").status_code == 409
    assert db.execute("SELECT count(*) FROM patient_results").fetchone()[0] == 1


def test_platform_admin_can_repair_mixed_result(login, db, mixed_result):
    patient, result = mixed_result
    login("platform").post(f"/patient-results/edit/{result}", data={
        "clinic_id": 2, "patient_id": patient, "test_name": SECRET, "result_text": "t"})
    assert SECRET in login("admin_b").get("/patient-results").text


def test_doctor_of_other_clinic_cannot_be_booked(db):
    from repositories.appointment_repository import create_appointment
    doctor = db.execute("SELECT id FROM doctors WHERE clinic_id=2").fetchone()[0]
    with pytest.raises(ValueError):
        create_appointment(1, doctor, 5, "Ali", "1", date.today(), time(10), 1)
