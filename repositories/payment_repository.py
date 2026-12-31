
import uuid

from database import get_connection


CLINIC_ID = 1


def complete_demo_payment(appointment_id, patient_telegram_id):
    """
    Compass klinikasi uchun demo to'lov.

    Haqiqiy pul yechilmaydi.
    To'lov summasi appointments jadvalidan olinadi.
    Bemor faqat o'z qabuliga to'lov qila oladi.
    """

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            # Qabulni tekshiramiz va parallel so'rovlar uchun bloklaymiz.
            cursor.execute(
                """
                SELECT
                    id,
                    consultation_price,
                    status,
                    payment_status
                FROM appointments
                WHERE id = %s
                  AND clinic_id = %s
                  AND patient_telegram_id = %s
                FOR UPDATE
                """,
                (appointment_id, CLINIC_ID, patient_telegram_id),
            )

            appointment = cursor.fetchone()

            if not appointment:
                connection.rollback()
                return {
                    "success": False,
                    "message": "Qabul topilmadi yoki sizga tegishli emas.",
                }

            (
                saved_appointment_id,
                amount,
                appointment_status,
                payment_status,
            ) = appointment

            if appointment_status == "cancelled":
                connection.rollback()
                return {
                    "success": False,
                    "message": "Bekor qilingan qabul uchun to'lov qilib bo'lmaydi.",
                }

            # To'lov avval bajarilgan bo'lsa, ikkinchi marta yozmaymiz.
            if payment_status == "paid":
                connection.rollback()
                return {
                    "success": True,
                    "already_paid": True,
                    "appointment_id": saved_appointment_id,
                    "amount": amount,
                    "message": "Bu qabul uchun to'lov avval amalga oshirilgan.",
                }

            # Avvalgi to'lov yozuvi mavjudligini tekshiramiz.
            cursor.execute(
                """
                SELECT id, status
                FROM payments
                WHERE appointment_id = %s
                FOR UPDATE
                """,
                (saved_appointment_id,),
            )

            existing_payment = cursor.fetchone()

            transaction_id = f"DEMO-{uuid.uuid4().hex}"

            if existing_payment:
                payment_id, existing_status = existing_payment

                cursor.execute(
                    """
                    UPDATE payments
                    SET amount = %s,
                        payment_method = 'demo',
                        transaction_id = %s,
                        status = 'paid',
                        paid_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    (amount, transaction_id, payment_id),
                )

            else:
                cursor.execute(
                    """
                    INSERT INTO payments (
                        appointment_id,
                        amount,
                        payment_method,
                        transaction_id,
                        status,
                        paid_at
                    )
                    VALUES (%s, %s, 'demo', %s, 'paid', CURRENT_TIMESTAMP)
                    RETURNING id
                    """,
                    (saved_appointment_id, amount, transaction_id),
                )

                payment_id = cursor.fetchone()[0]

            # Qabulning to'lov holatini yangilaymiz.
            cursor.execute(
                """
                UPDATE appointments
                SET payment_status = 'paid'
                WHERE id = %s
                  AND clinic_id = %s
                """,
                (saved_appointment_id, CLINIC_ID),
            )

            connection.commit()

            return {
                "success": True,
                "already_paid": False,
                "payment_id": payment_id,
                "appointment_id": saved_appointment_id,
                "amount": amount,
                "transaction_id": transaction_id,
                "message": "Demo to'lov muvaffaqiyatli amalga oshirildi.",
            }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
