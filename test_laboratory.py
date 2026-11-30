from repositories.laboratory_repository import (
    get_all_laboratory,
    get_laboratory_by_id,
    create_laboratory,
    update_laboratory,
    delete_laboratory,
)


print("1. Barcha laboratoriya ma'lumotlari:")
columns, rows = get_all_laboratory()
print(columns)
print(rows)


print("\n2. Test ma'lumot qo'shish:")

result = create_laboratory(
    clinic_id=1,
    name="Test - Umumiy qon tahlili",
    category="Qon tahlillari",
    description="Test uchun laboratoriya tahlili",
    price=50000,
    preparation="Och qoringa kelish tavsiya etiladi",
)

print("Yaratilgan ID:", result)


print("\n3. Yangi ma'lumotni tekshirish:")

if result:
    laboratory_id = result[0]
    laboratory = get_laboratory_by_id(laboratory_id)
    print(laboratory)


    print("\n4. Ma'lumotni tahrirlash:")

    update_laboratory(
        laboratory_id=laboratory_id,
        clinic_id=1,
        name="Test - Umumiy qon tahlili UPDATED",
        category="Qon tahlillari",
        description="Yangilangan test",
        price=60000,
        preparation="8 soat och qoringa",
    )

    updated = get_laboratory_by_id(laboratory_id)
    print(updated)


    print("\n5. Ma'lumotni o'chirish:")

    delete_laboratory(laboratory_id)

    deleted = get_laboratory_by_id(laboratory_id)
    print("O'chirilgandan keyin:", deleted)


print("\nTEST YAKUNLANDI!")