from getpass import getpass

from database import fetch_one
from auth import hash_password


print("=== ClinicBot Admin yaratish ===")

full_name = input("Admin ismi: ").strip()
username = input("Login: ").strip()
password = getpass("Parol: ")
password_confirm = getpass("Parolni qayta kiriting: ")

clinic_id = 1
role = "clinic_admin"
phone = None


if not full_name or not username or not password:
    print("Barcha kerakli maydonlarni to'ldiring!")
    exit()

if password != password_confirm:
    print("Parollar mos kelmadi!")
    exit()

if len(password) < 8:
    print("Parol kamida 8 ta belgidan iborat bo'lishi kerak!")
    exit()


password_hash = hash_password(password)


query = """
    INSERT INTO admin_users (
        clinic_id,
        full_name,
        username,
        password_hash,
        role,
        phone,
        is_active
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    RETURNING id
"""

try:
    result = fetch_one(
        query,
        (
            clinic_id,
            full_name,
            username,
            password_hash,
            role,
            phone,
            True,
        )
    )

    print()
    print("Admin muvaffaqiyatli yaratildi!")
    print(f"Admin ID: {result[0]}")
    print(f"Login: {username}")

except Exception as error:
    print("Admin yaratishda xatolik yuz berdi:")
    print(error)