from repositories.clinic_settings_repository import get_clinic_ai_status

# Klinikalar AI holatini tekshirish
clinic_id = 1

status = get_clinic_ai_status(clinic_id)

print(f"Clinic ID: {clinic_id}")
print(f"AI holati: {status}")

if status:
    print("✅ AI yoqilgan")
else:
    print("🔴 AI o'chirilgan")