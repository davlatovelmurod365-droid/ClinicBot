from repositories.clinic_settings_repository import (
    get_clinic_ai_status,
    get_clinic_admin_ai_status
)

clinic_id = 1

platform_status = get_clinic_ai_status(clinic_id)
clinic_status = get_clinic_admin_ai_status(clinic_id)

print("PLATFORM ADMIN AI:", platform_status)
print("CLINIC ADMIN AI:", clinic_status)

if platform_status and clinic_status:
    print("AI NATIJASI: FAOL")
else:
    print("AI NATIJASI: O'CHIRILGAN")