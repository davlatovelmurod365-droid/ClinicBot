
from repositories.diagnostics_repository import (
    get_all_diagnostics,
    create_diagnostic,
    get_diagnostic_by_id,
    update_diagnostic,
    delete_diagnostic,
)

# 1. Barcha diagnostikalarni ko'rish
columns, rows = get_all_diagnostics()
print("USTUNLAR:", columns)
print("DIAGNOSTIKALAR:", rows)

# 2. Yangi diagnostika qo'shish
diagnostic_id = create_diagnostic(
    clinic_id=1,
    name="Qorin bo'shlig'i UTT",
    category="UTT",
    description="Qorin bo'shlig'i organlarini ultratovush tekshiruvi",
    price=150000,
    preparation="Tekshiruvdan oldin 6 soat ovqatlanmaslik",
)

print("YANGI ID:", diagnostic_id)

# 3. Qo'shilgan diagnostikani olish
diagnostic = get_diagnostic_by_id(diagnostic_id)
print("YANGI DIAGNOSTIKA:", diagnostic)

# 4. Tahrirlash
updated = update_diagnostic(
    diagnostic_id=diagnostic_id,
    clinic_id=1,
    name="Qorin bo'shlig'i UTT (yangilangan)",
    category="UTT",
    description="Yangilangan tavsif",
    price=180000,
    preparation="4-6 soat ovqatlanmaslik",
)

print("TAHRIRLANDI:", updated)

# 5. O'chirish
deleted = delete_diagnostic(diagnostic_id)
print("O'CHIRILDI:", deleted)
