from repositories.patients_repository import (
    get_all_patients,
    get_patients_by_clinic,
    get_patient_by_id,
    create_patient,
    update_patient,
    delete_patient,
)


print("=== PATIENTS CRUD TEST BOSHLANDI ===")


# 1. CREATE — bemor qo'shish
patient_id = create_patient(
    clinic_id=1,
    full_name="Test Bemor",
    phone="+998901234567",
    telegram_id=999999999,
    birth_date="1995-05-15"
)

print(f"CREATE: Bemor yaratildi. ID = {patient_id}")


# 2. READ — ID orqali bemorni olish
patient = get_patient_by_id(patient_id)

print("READ BY ID:", patient)


# 3. READ — barcha bemorlarni olish
columns, rows = get_all_patients()

print("ALL PATIENTS:")
print(columns)
print(rows)


# 4. READ — klinika bemorlarini olish
columns, rows = get_patients_by_clinic(1)

print("CLINIC PATIENTS:")
print(rows)


# 5. UPDATE — bemorni tahrirlash
updated = update_patient(
    patient_id=patient_id,
    clinic_id=1,
    full_name="Test Bemor Yangilandi",
    phone="+998901112233",
    telegram_id=999999999,
    birth_date="1996-06-20"
)

print(f"UPDATE: {updated} ta yozuv o'zgartirildi")


# Yangilangan bemorni tekshirish
patient = get_patient_by_id(patient_id)

print("UPDATED PATIENT:", patient)


# 6. DELETE — bemorni o'chirish
deleted = delete_patient(patient_id)

print(f"DELETE: {deleted} ta yozuv o'chirildi")


# 7. O'chirilganini tekshirish
patient = get_patient_by_id(patient_id)

print("AFTER DELETE:", patient)


print("=== PATIENTS CRUD TEST YAKUNLANDI ===")