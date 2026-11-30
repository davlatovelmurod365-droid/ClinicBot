from repositories.doctor_repository import (
    get_all_doctors,
    get_doctor_by_id,
    get_doctors_by_specialty,
    get_doctors_by_clinic,
)


print("\n========== BARCHA SHIFOKORLAR ==========")

columns, doctors = get_all_doctors()

print(columns)

for doctor in doctors:
    print(doctor)


print("\n========== ID=1 SHIFOKOR ==========")

doctor = get_doctor_by_id(1)
print(doctor)


print("\n========== KARDIOLOG SHIFOKORLAR ==========")

columns, doctors = get_doctors_by_specialty("Kardiolog")

for doctor in doctors:
    print(doctor)


print("\n========== 1-KLINIKA SHIFOKORLARI ==========")

columns, doctors = get_doctors_by_clinic(1)

for doctor in doctors:
    print(doctor)