
from repositories.laboratory_repository import (
    create_laboratory,
    get_all_laboratory,
)

print("LABORATORY INSERT TEST STARTED")

result = create_laboratory(
    clinic_id=2,
    name="TEST LABORATORIYA",
    category="TEST",
    description="Repository sinovi",
    price=1000,
    preparation="Sinov uchun",
)

print("INSERT RESULT:", result)

columns, rows = get_all_laboratory(2)

print("\nMERIDIAN LABORATORY COUNT:", len(rows))

for row in rows:
    print(dict(zip(columns, row)))
