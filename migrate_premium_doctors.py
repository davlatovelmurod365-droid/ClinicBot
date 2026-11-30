
import re

from database import get_connection
from handlers.doctors_premium_demo import specialties


CLINIC_ID = 1


def migrate_premium_doctors():

    # Barcha shifokorlarni tayyorlaymiz
    doctors_data = []

    for specialty_name, specialty_data in specialties.items():

        for doctor in specialty_data["doctors"]:

            experience = int(
                re.search(r"\d+", doctor["experience"]).group()
            )

            price = int(
                re.sub(r"\D", "", doctor["price"])
            )

            doctors_data.append((
                CLINIC_ID,
                doctor["name"],
                specialty_name,
                experience,
                doctor["phone"],
                doctor["days"],
                doctor["time"],
                price
            ))

    # 21 ta shifokor borligini tekshiramiz
    if len(doctors_data) != 21:
        raise ValueError(
            f"Shifokorlar soni 21 emas: {len(doctors_data)}"
        )

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            # Takroriy yozuvlardan himoya
            cursor.execute(
                "SELECT COUNT(*) FROM doctors WHERE clinic_id = %s",
                (CLINIC_ID,)
            )

            existing_count = cursor.fetchone()[0]

            if existing_count > 0:
                raise Exception(
                    "Premium Medical bazasida shifokorlar mavjud. "
                    "Takroriy kiritish to'xtatildi."
                )

            # Barcha shifokorlarni bitta tranzaksiyada kiritamiz
            query = """
                INSERT INTO doctors (
                    clinic_id,
                    full_name,
                    specialty,
                    experience,
                    phone,
                    working_days,
                    working_hours,
                    consultation_price
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """

            cursor.executemany(query, doctors_data)

        connection.commit()

        print("✅ Premium Medical uchun 21 ta shifokor kiritildi!")

    except Exception as e:
        connection.rollback()
        print(f"❌ Xatolik: {e}")
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    migrate_premium_doctors()
