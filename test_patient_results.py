from repositories.patient_results_repository import (
    get_all_patient_results,
    get_patient_results_by_clinic,
    get_results_by_patient,
    get_patient_result_by_id,
    create_patient_result,
    update_patient_result,
    delete_patient_result,
)


print("=== PATIENT RESULTS CRUD TEST BOSHLANDI ===")


# CREATE
result_id = create_patient_result(
    clinic_id=1,
    patient_id=2,
    test_name="Umumiy qon tahlili",
    result_text="Demo natija: Gemoglobin 140 g/L",
    result_date="2026-11-20",
    doctor_name="Demo Shifokor"
)

print(f"CREATE: Natija yaratildi. ID = {result_id}")


# READ BY ID
result = get_patient_result_by_id(result_id)
print("READ BY ID:", result)


# READ ALL
columns, rows = get_all_patient_results()
print("ALL RESULTS:")
print(columns)
print(rows)


# READ BY CLINIC
columns, rows = get_patient_results_by_clinic(2)
print("CLINIC RESULTS:")
print(rows)


# READ BY PATIENT
columns, rows = get_results_by_patient(1)
print("PATIENT RESULTS:")
print(rows)


# UPDATE
updated = update_patient_result(
    result_id=result_id,
    clinic_id=1,
    patient_id=2,
    test_name="Umumiy qon tahlili — yangilandi",
    result_text="Demo natija yangilandi: Gemoglobin 145 g/L",
    result_date="2026-11-20",
    doctor_name="Demo Shifokor 2"
)

print(f"UPDATE: {updated} ta yozuv o'zgartirildi")


# READ AFTER UPDATE
result = get_patient_result_by_id(result_id)
print("UPDATED RESULT:", result)


# DELETE
deleted = delete_patient_result(result_id)
print(f"DELETE: {deleted} ta yozuv o'chirildi")


# CHECK DELETE
result = get_patient_result_by_id(result_id)
print("AFTER DELETE:", result)


print("=== PATIENT RESULTS CRUD TEST YAKUNLANDI ===")