from auth import hash_password
from database import execute_query

print("=== MERIDIAN ADMIN YARATISH ===")

username = input("Login kiriting: ").strip()
full_name = input("Ism-familiya kiriting: ").strip()

password = input("Parol kiriting: ")
password_confirm = input("Parolni qayta kiriting: ")

if password != password_confirm:
    print("Parollar mos kelmadi!")
    exit()

if not username or not password:
    print("Login va parol bo'sh bo'lishi mumkin emas!")
    exit()

password_hash = hash_password(password)

result = execute_query(
    """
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
    """,
    (
        2,
        full_name,
        username,
        password_hash,
        "clinic_admin",
        None,
        True
    )
)

if result:
    print("\nMeridian admin muvaffaqiyatli yaratildi!")
    print("Login:", username)
    print("Clinic ID: 2")
else:
    print("\nAdmin yaratishda xatolik yuz berdi!")