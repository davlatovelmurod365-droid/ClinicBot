from services.clinic_ai_context import get_clinic_ai_context

clinic_id = 1

context = get_clinic_ai_context(clinic_id)

print("=" * 50)
print("AI UCHUN KLINIKA MA'LUMOTLARI")
print("=" * 50)

print(context)

print("\n" + "=" * 50)
print("TEST MUVAFFAQIYATLI")
print("=" * 50)