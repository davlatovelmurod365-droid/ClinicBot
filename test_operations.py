from repositories.operations_repository import (
    get_all_operations,
    get_operation_by_id,
    create_operation,
    update_operation,
    delete_operation,
)

print("1. Barcha operatsiyalar:")
columns, rows = get_all_operations()
print(columns)
print(rows)


print("\n2. Test operatsiyasi qo'shish:")

result = create_operation(
    clinic_id=1,
    name="Test - Appendektomiya",
    category="Jarrohlik",
    description="Test uchun appendektomiya operatsiyasi",
    price=5000000,
    duration="60 daqiqa",
    preparation="Operatsiyadan oldin shifokor ko'rigidan o'tish",
)

print("Yaratilgan ID:", result)


if result:

    operation_id = result[0]

    print("\n3. Yangi ma'lumotni tekshirish:")

    operation = get_operation_by_id(operation_id)
    print(operation)


    print("\n4. Ma'lumotni tahrirlash:")

    update_operation(
        operation_id=operation_id,
        clinic_id=1,
        name="Test - Appendektomiya UPDATED",
        category="Jarrohlik",
        description="Yangilangan test operatsiyasi",
        price=5500000,
        duration="75 daqiqa",
        preparation="Yangilangan tayyorgarlik",
    )

    updated = get_operation_by_id(operation_id)
    print(updated)


    print("\n5. Ma'lumotni o'chirish:")

    delete_operation(operation_id)

    deleted = get_operation_by_id(operation_id)
    print("O'chirilgandan keyin:", deleted)


print("\nTEST YAKUNLANDI!")