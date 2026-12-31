"""
Klinikalarga ko'rsatish va haqiqiy Telegram'da xavfsiz sinash uchun demo.

    python demo.py bot      sinov botini ishga tushiradi
    python demo.py panel    demo panel: http://127.0.0.1:8001

Demo alohida "clinicbot_demo" bazasida ishlaydi. Baza birinchi marta
o'zi yaratiladi va o'ylab topilgan ma'lumot bilan to'ldiriladi.
Haqiqiy klinikalar bazasiga yozilmaydi va ularning botlari ulanmaydi.

Bot uchun .env ga BotFather'dan olingan YANGI bot tokenini qo'shing:
    TEST_BOT_TOKEN=...
"""
import asyncio
import os
import secrets
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql

from migrate import apply_migrations

ROOT = Path(__file__).resolve().parent
DEMO_DB = "clinicbot_demo"
CLINIC_ID = 1
DEMO_LOGIN = "demo"


def connect(database):
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD"),
        dbname=database, autocommit=True, connect_timeout=5,
    )


def create_demo_database(name=DEMO_DB):
    """Baza bor bo'lsa, unga tegmaydi va False qaytaradi."""
    with connect("postgres") as connection:
        if connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (name,)
        ).fetchone():
            return False

        connection.execute(
            sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'")
            .format(sql.Identifier(name))
        )

    schema = (ROOT / "db" / "schema.sql").read_text(encoding="utf-8")

    try:
        with connect(name) as connection:
            connection.execute(schema)
            connection.execute("SET search_path TO public")
            apply_migrations(connection)
            fill_demo_data(connection)
    except Exception:
        # Yarim to'lgan baza keyingi ishga tushirishga xalaqit bermasin.
        with connect("postgres") as connection:
            connection.execute(
                sql.SQL("DROP DATABASE {}").format(sql.Identifier(name))
            )
        raise

    return True


def fill_demo_data(connection):
    """Hamma ism, narx va raqamlar o'ylab topilgan."""
    connection.execute(
        "INSERT INTO clinics (id, name, phone, address, working_hours) VALUES "
        "(%s, 'Demo Klinika', '+998 00 000 00 00', 'Demo manzil', '08:00 – 18:00')",
        (CLINIC_ID,),
    )
    connection.execute("SELECT setval('clinics_id_seq', %s)", (CLINIC_ID,))
    connection.execute(
        "INSERT INTO clinic_bot_settings (clinic_id) VALUES (%s)", (CLINIC_ID,)
    )

    doctors = (
        ("Demo Shifokor Birinchi", "Terapevt", 12, "Dushanba – Shanba", 120000),
        ("Demo Shifokor Ikkinchi", "Kardiolog", 15, "Dushanba – Juma", 180000),
        ("Demo Shifokor Uchinchi", "Pediatr", 8, "Dushanba – Shanba", 130000),
        ("Demo Shifokor To'rtinchi", "Nevrolog", 10, "Seshanba – Shanba", 160000),
    )
    for name, specialty, experience, days, price in doctors:
        connection.execute(
            "INSERT INTO specialties (clinic_id, name) VALUES (%s, %s)",
            (CLINIC_ID, specialty),
        )
        connection.execute(
            "INSERT INTO doctors (clinic_id, full_name, specialty, experience, "
            "phone, working_days, working_hours, consultation_price) "
            "VALUES (%s, %s, %s, %s, '', %s, '09:00 – 17:00', %s)",
            (CLINIC_ID, name, specialty, experience, days, price),
        )

    services = {
        "diagnostics": (("Elektrokardiogramma", "Yurak", 80000),
                        ("Qorin bo'shlig'i UZI", "UZI", 150000)),
        "laboratory": (("Umumiy qon tahlili", "Qon tahlillari", 60000),
                       ("Qondagi qand", "Qon tahlillari", 30000)),
        "treatment": (("Fizioterapiya", "Muolajalar", 90000),),
        "operations": (("Demo operatsiya", "Umumiy jarrohlik", 3000000),),
    }
    for table, items in services.items():
        for name, category, price in items:
            connection.execute(
                sql.SQL(
                    "INSERT INTO {} (clinic_id, name, category, description, "
                    "price, preparation) VALUES (%s, %s, %s, "
                    "'Namunaviy ma''lumot', %s, 'Klinika xodimidan so''rang')"
                ).format(sql.Identifier(table)),
                (CLINIC_ID, name, category, price),
            )


def is_clinic_token(token, real_database):
    """Bu token haqiqiy klinikaniki emasligini tekshiradi (faqat o'qiydi)."""
    from security import hash_token

    with connect(real_database) as connection:
        connection.read_only = True
        return connection.execute(
            "SELECT 1 FROM clinic_bot_settings WHERE bot_token_hash = %s",
            (hash_token(token),),
        ).fetchone() is not None


def reset_demo_admin():
    """Har ishga tushganda demo admin uchun yangi parol yaratadi."""
    from auth import hash_password

    password = secrets.token_urlsafe(9)

    with connect(DEMO_DB) as connection:
        connection.execute(
            "INSERT INTO admin_users (clinic_id, full_name, username, "
            "password_hash, role) VALUES (%s, 'Demo Admin', %s, %s, 'clinic_admin') "
            "ON CONFLICT (username) DO UPDATE "
            "SET password_hash = EXCLUDED.password_hash, is_active = TRUE",
            (CLINIC_ID, DEMO_LOGIN, hash_password(password)),
        )

    return password


def run_bot(real_database):
    token = (os.getenv("TEST_BOT_TOKEN") or "").strip()

    if not token:
        raise SystemExit(__doc__)

    if is_clinic_token(token, real_database):
        raise SystemExit(
            "Bu token haqiqiy klinikaga ulangan. BotFather'da yangi bot oching."
        )

    from logging_setup import setup_logging
    from main import main

    setup_logging("demo_bot")
    asyncio.run(main([{
        "clinic_id": CLINIC_ID, "token": token, "bot_username": "sinov boti",
    }]))


def run_panel():
    password = reset_demo_admin()
    print(f"\nManzil: http://127.0.0.1:8001\nLogin:  {DEMO_LOGIN}\nParol:  {password}\n")

    import uvicorn
    uvicorn.run("web_app:app", host="127.0.0.1", port=8001)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) == 2 else ""

    if command not in ("bot", "panel"):
        raise SystemExit(__doc__)

    load_dotenv(ROOT / ".env")
    real_database = os.getenv("DB_NAME", "premium_medical")

    # Shu qatordan keyin dasturning hamma qismi faqat demo baza bilan ishlaydi.
    os.environ["DB_NAME"] = DEMO_DB

    if create_demo_database():
        print("Demo baza yaratildi.")

    if command == "bot":
        run_bot(real_database)
    else:
        run_panel()
