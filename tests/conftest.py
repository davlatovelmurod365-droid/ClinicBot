"""
Testlar uchun umumiy sozlamalar.

MUHIM: testlar faqat nomi "_test" bilan tugaydigan alohida bazada ishlaydi.
Haqiqiy klinika bazasiga hech narsa yozilmaydi va Telegram'ga ulanilmaydi.
"""
import os
import sys
import tempfile
from pathlib import Path

import psycopg
import pytest
from cryptography.fernet import Fernet
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

TEST_DB = os.environ.get("TEST_DB_NAME", "clinicbot_test")
if not TEST_DB.endswith("_test"):
    raise RuntimeError("Test bazasi nomi '_test' bilan tugashi shart!")

# .env dan faqat bazaga ulanish ma'lumotlari olinadi.
_env = {k.strip(): v for k, v in dotenv_values(ROOT / ".env").items()}
for _key in ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD"):
    if _env.get(_key):
        os.environ.setdefault(_key, _env[_key])

# Haqiqiy maxfiy kalitlar o'rniga test qiymatlari ishlatiladi.
os.environ["DB_NAME"] = TEST_DB
os.environ["SECRET_KEY"] = "test-secret-key-for-automated-tests-only"
os.environ["ENCRYPTION_KEY"] = Fernet.generate_key().decode()
os.environ["GEMINI_API_KEY"] = ""
os.environ["SESSION_HTTPS_ONLY"] = "false"
os.environ["LOG_DIR"] = tempfile.mkdtemp(prefix="clinicbot_logs_")

import database  # noqa: E402
import migrate  # noqa: E402
from auth import pwd_context  # noqa: E402

PASSWORD = "Test-parol-123"
# Testlar tez ishlashi uchun bcrypt eng kam aylanish soni bilan ishlatiladi.
PASSWORD_HASH = pwd_context.using(bcrypt__rounds=4).hash(PASSWORD)
TABLES = (
    "payments, appointments, patient_results, patients, patient_preferences, "
    "doctors, specialties, diagnostics, laboratory, treatment, operations, "
    "clinic_bot_settings, admin_users, clinics"
)


@pytest.fixture
def db():
    """Har bir testdan oldin test bazasini toza holatga keltiradi."""
    assert database.DB_NAME.endswith("_test")
    import login_guard
    login_guard._failures.clear()
    with psycopg.connect(
        host=database.DB_HOST, port=database.DB_PORT, dbname=database.DB_NAME,
        user=database.DB_USER, password=database.DB_PASSWORD, autocommit=True,
    ) as connection:
        name = connection.execute("SELECT current_database()").fetchone()[0]
        assert name.endswith("_test")
        migrate.apply_migrations(connection)
        connection.execute(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE")
        for clinic_id, clinic_name in ((1, "Klinika A"), (2, "Klinika B")):
            connection.execute(
                "INSERT INTO clinics (id, name, phone, address, working_hours, "
                "landmark, google_maps_url, latitude, longitude) "
                "VALUES (%s, %s, '+998710000000', 'Manzil', '09:00-18:00', "
                "'Metro', 'https://maps.example/x', 41.3, 69.2)",
                (clinic_id, clinic_name),
            )
            connection.execute(
                "INSERT INTO clinic_bot_settings (clinic_id) VALUES (%s)",
                (clinic_id,),
            )
            connection.execute(
                "INSERT INTO specialties (clinic_id, name) VALUES (%s, 'Kardiolog')",
                (clinic_id,),
            )
            connection.execute(
                "INSERT INTO doctors (clinic_id, full_name, specialty, experience, "
                "phone, working_days, working_hours, consultation_price) "
                "VALUES (%s, %s, 'Kardiolog', 5, '1', 'Dushanba – Yakshanba', "
                "'09:00 – 17:00', 100000)",
                (clinic_id, f"Shifokor {clinic_name}"),
            )
        connection.execute("SELECT setval('clinics_id_seq', 100)")
        for username, role, clinic_id in (
            ("platform", "platform_admin", None),
            ("admin_a", "clinic_admin", 1),
            ("admin_b", "clinic_admin", 2),
        ):
            connection.execute(
                "INSERT INTO admin_users (clinic_id, full_name, username, "
                "password_hash, role) VALUES (%s, %s, %s, %s, %s)",
                (clinic_id, username, username, PASSWORD_HASH, role),
            )
        yield connection


@pytest.fixture
def login(db):
    """login("admin_a") — tizimga kirgan brauzer o'rnini bosadi."""
    from fastapi.testclient import TestClient
    from web_app import app

    def _login(username):
        client = TestClient(
            app, follow_redirects=False,
            headers={"Origin": "http://testserver"},
            raise_server_exceptions=False,
        )
        response = client.post(
            "/login", data={"username": username, "password": PASSWORD}
        )
        assert response.status_code == 303
        return client

    return _login


@pytest.fixture(scope="session")
def main_module():
    import main
    return main


@pytest.fixture
def chat(db, main_module):
    """
    Soxta Telegram: xabar Dispatcher'ga beriladi, bot javobi esa
    Telegram'ga yuborilmasdan ro'yxatga yig'iladi.
    """
    import asyncio
    from datetime import datetime, timezone

    from aiogram import Bot
    from aiogram.client.session.base import BaseSession
    from aiogram.types import Chat, Contact, Message, Update, User

    class FakeSession(BaseSession):
        def __init__(self):
            super().__init__()
            self.sent = []

        async def close(self):
            pass

        async def make_request(self, bot, method, timeout=None):
            self.sent.append(method)
            return True

        async def stream_content(self, *args, **kwargs):
            yield b""

    class Conversation:
        def __init__(self, clinic_id=1, user_id=500):
            self.session = FakeSession()
            self.bot = Bot(
                token=f"{1000 + clinic_id}:{'A' * 35}", session=self.session
            )
            self.bot.clinic_id = clinic_id
            self.user_id = user_id
            self.counter = 0

        def send(self, text=None, contact=None):
            self.counter += 1
            before = len(self.session.sent)
            message = Message(
                message_id=self.counter,
                date=datetime.now(timezone.utc),
                chat=Chat(id=self.user_id, type="private"),
                from_user=User(id=self.user_id, is_bot=False, first_name="T"),
                text=text,
                contact=Contact(**contact) if contact else None,
            )
            asyncio.run(main_module.dp.feed_update(
                self.bot, Update(update_id=self.counter, message=message)
            ))
            replies = self.session.sent[before:]
            return "\n".join(
                getattr(item, "text", None) or "" for item in replies
            )

        def buttons(self):
            for item in reversed(self.session.sent):
                markup = getattr(item, "reply_markup", None)
                if markup is not None and hasattr(markup, "keyboard"):
                    return [b.text for row in markup.keyboard for b in row]
            return []

    main_module.dp.storage.storage.clear()
    return Conversation
