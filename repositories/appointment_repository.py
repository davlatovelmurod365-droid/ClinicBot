from database import get_connection


def create_appointment(
    clinic_id,
    doctor_id,
    patient_telegram_id,
    patient_name,
    patient_phone,
    appointment_date,
    appointment_time,
    consultation_price,
    status="pending",
    payment_status="unpaid",
):
    """
    Qabulni saqlaydi va shu klinika + shifokor + sana uchun
    navbat raqamini atomar tarzda ajratadi.

    Bekor qilingan qabullar ham MAX(queue_number) hisobida qoladi:
    navbat raqamlari qayta ishlatilmaydi.

    Reception moduli yaratilganda ham aynan shu funksiyadan foydalanadi.
    """
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            # Bir klinika, shifokor va sana uchun navbat ajratishni
            # ketma-ket bajarish orqali parallel yozilishlarda takrorlanishni oldini olamiz.
            lock_key = f"{doctor_id}:{appointment_date}"
            cursor.execute(
                "SELECT pg_advisory_xact_lock(%s, hashtext(%s))",
                (clinic_id, lock_key),
            )

            cursor.execute(
                """
                SELECT COALESCE(MAX(queue_number), 0) + 1
                FROM appointments
                WHERE clinic_id = %s
                  AND doctor_id = %s
                  AND appointment_date = %s
                """,
                (clinic_id, doctor_id, appointment_date),
            )
            queue_number = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO appointments (
                    clinic_id,
                    doctor_id,
                    patient_telegram_id,
                    patient_name,
                    patient_phone,
                    appointment_date,
                    appointment_time,
                    consultation_price,
                    status,
                    payment_status,
                    queue_number
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, queue_number
                """,
                (
                    clinic_id,
                    doctor_id,
                    patient_telegram_id,
                    patient_name,
                    patient_phone,
                    appointment_date,
                    appointment_time,
                    consultation_price,
                    status,
                    payment_status,
                    queue_number,
                ),
            )

            appointment_id, saved_queue_number = cursor.fetchone()
            connection.commit()
            return appointment_id, saved_queue_number

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
