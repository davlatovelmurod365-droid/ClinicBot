from repositories.treatment_repository import (
    get_all_treatment,
    get_treatment_by_id,
    create_treatment,
    update_treatment,
    delete_treatment,
)

print("1. Barcha muolajalar:")
columns, rows = get_all_treatment()
print(columns)
print(rows)


print("\n2. Test muolajasi qo'shish:")

result = create_treatment(
    clinic_id=1,
    name="Test - Fizioterapiya",
    category="Fizioterapiya",
    description="Test uchun fizioterapiya muolajasi",
    price=100000,
    duration="30 daqiqa",
    preparation="Maxsus tayyorgarlik talab qilinmaydi",
)

print("Yaratilgan ID:", result)


if result:

    treatment_id = result[0]

    print("\n3. Yangi ma'lumotni tekshirish:")

    treatment = get_treatment_by_id(treatment_id)
    print(treatment)


    print("\n4. Ma'lumotni tahrirlash:")

    update_treatment(
        treatment_id=treatment_id,
        clinic_id=1,
        name="Test - Fizioterapiya UPDATED",
        category="Fizioterapiya",
        description="Yangilangan test muolajasi",
        price=120000,
        duration="40 daqiqa",
        preparation="Tayyorgarlik talab qilinmaydi",
    )

    updated = get_treatment_by_id(treatment_id)
    print(updated)


    print("\n5. Ma'lumotni o'chirish:")

    delete_treatment(treatment_id)

    deleted = get_treatment_by_id(treatment_id)
    print("O'chirilgandan keyin:", deleted)


print("\nTEST YAKUNLANDI!")