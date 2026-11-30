
from services.clinic_ai_context import get_clinic_ai_context


def test_clinic(clinic_id, clinic_name):
    print("\n" + "=" * 50)
    print(f"KLINIKA: {clinic_name}")
    print(f"CLINIC ID: {clinic_id}")
    print("=" * 50)

    context = get_clinic_ai_context(clinic_id)

    print(context)

    print("\nSHIFOKORLAR SONI:")

    doctors_section = context.split("SHIFOKORLAR:")[1]
    doctors_section = doctors_section.split("LABORATORIYA TAHLILLARI:")[0]

    print("Shifokor yozuvlari:", doctors_section.count("- Ism:"))


if __name__ == "__main__":
    test_clinic(1, "Premium Medical")
    test_clinic(2, "Meridian Medical")
