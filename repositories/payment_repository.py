"""
To'lov yozuvlari. Har bir qabulga bitta to'lov yozuvi to'g'ri keladi.

Holatlar:  pending (boshlandi)  ->  paid (pul tushgani tasdiqlandi)

"paid" holatini faqat confirm_payment qo'yadi va u summani, usulni hamda
qabul bekor qilinmaganini tekshiradi. Haqiqiy provayder (Click, Payme)
ulanganda ham aynan shu ikki funksiya ishlatiladi.
"""
from database import get_connection


class PaymentError(Exception):
    """To'lovni qabul qilib bo'lmaydi. code dasturga sababini aytadi."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def start_payment(appointment_id, patient_telegram_id, clinic_id, method):
    """
    Bemorning o'z qabuli uchun to'lovni boshlaydi (hali to'langan emas).
    Summa bemordan emas, qabul yozuvidan olinadi.
    """
    with get_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT consultation_price, status, payment_status
            FROM appointments
            WHERE id = %s
              AND clinic_id = %s
              AND patient_telegram_id = %s
            FOR UPDATE
            """,
            (appointment_id, clinic_id, patient_telegram_id),
        )
        appointment = cursor.fetchone()

        if appointment is None:
            raise PaymentError("not_found")

        amount, status, payment_status = appointment

        if status == "cancelled":
            raise PaymentError("cancelled")

        if payment_status == "paid":
            return {"already_paid": True, "appointment_id": appointment_id,
                    "amount": amount}

        # Tugallanmagan eski urinish bo'lsa, o'sha yozuv yangilanadi.
        cursor.execute(
            """
            INSERT INTO payments (appointment_id, amount, payment_method, status)
            VALUES (%s, %s, %s, 'pending')
            ON CONFLICT (appointment_id) DO UPDATE
            SET amount = EXCLUDED.amount,
                payment_method = EXCLUDED.payment_method,
                transaction_id = NULL,
                paid_at = NULL,
                status = 'pending'
            WHERE payments.status <> 'paid'
            RETURNING id
            """,
            (appointment_id, amount, method),
        )
        payment = cursor.fetchone()

        if payment is None:
            raise PaymentError("already_paid")

        return {"already_paid": False, "payment_id": payment[0],
                "appointment_id": appointment_id, "amount": amount}


def confirm_payment(payment_id, method, amount, transaction_id):
    """
    Provayder pul tushganini tasdiqlaganda chaqiriladi.

    Provayder bitta xabarni bir necha marta yuborishi mumkin: o'sha
    tranzaksiya qayta kelsa, ikkinchi marta yozilmaydi (False qaytadi).
    """
    if not transaction_id:
        raise PaymentError("no_transaction")

    with get_connection() as connection, connection.cursor() as cursor:
        # Avval qabul, keyin to'lov bloklanadi (start_payment dagi tartib).
        cursor.execute(
            """
            SELECT a.id, a.status
            FROM appointments a
            WHERE a.id = (SELECT appointment_id FROM payments WHERE id = %s)
            FOR UPDATE
            """,
            (payment_id,),
        )
        appointment = cursor.fetchone()

        if appointment is None:
            raise PaymentError("not_found")

        cursor.execute(
            """
            SELECT amount, payment_method, status, transaction_id
            FROM payments
            WHERE id = %s
            FOR UPDATE
            """,
            (payment_id,),
        )
        saved_amount, saved_method, status, saved_transaction = cursor.fetchone()

        if saved_method != method:
            raise PaymentError("wrong_method")

        if status == "paid":
            if saved_transaction == transaction_id:
                return False
            raise PaymentError("already_paid")

        if saved_amount != amount:
            raise PaymentError("wrong_amount")

        if appointment[1] == "cancelled":
            raise PaymentError("cancelled")

        cursor.execute(
            """
            UPDATE payments
            SET status = 'paid', transaction_id = %s, paid_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            (transaction_id, payment_id),
        )
        cursor.execute(
            "UPDATE appointments SET payment_status = 'paid' WHERE id = %s",
            (appointment[0],),
        )
        return True
