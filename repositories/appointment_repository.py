from database import execute_query, fetch_all, get_connection


# Bazadagi holat kodi va uning odamlarga ko'rinadigan nomi
STATUS_LABELS = {
    "pending": "Tasdiq kutilmoqda",
    "confirmed": "Tasdiqlangan",
    "completed": "Yakunlangan",
    "cancelled": "Bekor qilingan",
}

# Qaysi holatdan qaysi holatga o'tish mumkin.
# Yakunlangan va bekor qilingan qabul qayta o'zgartirilmaydi.
STATUS_TRANSITIONS = {
    "pending": ("confirmed", "cancelled"),
    "confirmed": ("completed", "cancelled"),
}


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
            cursor.execute(
                "SELECT 1 FROM doctors WHERE id = %s AND clinic_id = %s",
                (doctor_id, clinic_id),
            )

            if cursor.fetchone() is None:
                raise ValueError("Shifokor ushbu klinikaga tegishli emas!")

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


def get_appointments(
    clinic_id=None, status=None, date_from=None, date_to=None, limit=300
):
    """
    Admin panel uchun qabullar ro'yxati.
    clinic_id=None faqat Platform Admin uchun: barcha klinikalar.
    """
    conditions = ["TRUE"]
    params = []

    for condition, value in (
        ("a.clinic_id = %s", clinic_id),
        ("a.status = %s", status),
        ("a.appointment_date >= %s", date_from),
        ("a.appointment_date <= %s", date_to),
    ):
        if value is not None:
            conditions.append(condition)
            params.append(value)

    rows = fetch_all(
        """
        SELECT
            a.id,
            c.name,
            a.appointment_date,
            a.appointment_time,
            a.queue_number,
            a.patient_name,
            a.patient_phone,
            d.full_name,
            d.specialty,
            a.consultation_price,
            a.status,
            a.payment_status,
            p.payment_method
        FROM appointments a
        JOIN clinics c ON c.id = a.clinic_id
        JOIN doctors d ON d.id = a.doctor_id AND d.clinic_id = a.clinic_id
        LEFT JOIN payments p ON p.appointment_id = a.id
        WHERE """ + " AND ".join(conditions) + """
        ORDER BY a.appointment_date, a.appointment_time, a.id
        LIMIT %s
        """,
        (*params, limit),
    )

    keys = (
        "id", "clinic_name", "date", "time", "queue_number", "patient_name",
        "patient_phone", "doctor_name", "specialty", "price", "status",
        "payment_status", "payment_method",
    )

    return [dict(zip(keys, row)) for row in rows]


def change_appointment_status(appointment_id, new_status, clinic_id=None):
    """
    Qabul holatini o'zgartiradi. O'zgargan qatorlar sonini qaytaradi:
    0 bo'lsa, qabul topilmagan, begona klinikaniki yoki o'tish mumkin emas.
    """
    allowed_from = [
        old for old, targets in STATUS_TRANSITIONS.items()
        if new_status in targets
    ]

    query = "UPDATE appointments SET status = %s WHERE id = %s AND status = ANY(%s)"
    params = [new_status, appointment_id, allowed_from]

    if clinic_id is not None:
        query += " AND clinic_id = %s"
        params.append(clinic_id)

    return execute_query(query, params)
