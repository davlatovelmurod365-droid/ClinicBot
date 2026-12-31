
from database import fetch_all_with_columns, fetch_one, get_connection


# =========================
# READ - BEMORLAR RO'YXATI
# =========================

def get_all_patients(clinic_id=None, search=None, clinic_filter=None):
    search = (search or "").strip()

    # Clinic Admin uchun clinic_id,
    # Platform Admin uchun clinic_filter ishlatiladi.
    selected_clinic_id = (
        clinic_id if clinic_id is not None else clinic_filter
    )

    if selected_clinic_id is not None:
        if not isinstance(selected_clinic_id, int) or selected_clinic_id <= 0:
            raise ValueError("Klinika ID noto'g'ri!")

    query = """
        SELECT
            p.*,
            c.name AS clinic_name
        FROM patients p
        LEFT JOIN clinics c ON p.clinic_id = c.id
        WHERE 1 = 1
    """

    params = []

    if selected_clinic_id is not None:
        query += " AND p.clinic_id = %s"
        params.append(selected_clinic_id)

    if search:
        query += """
            AND (
                p.full_name ILIKE %s
                OR COALESCE(p.phone, '') ILIKE %s
            )
        """

        search_value = f"%{search}%"
        params.extend([search_value, search_value])

    query += " ORDER BY p.id"

    if params:
        return fetch_all_with_columns(query, tuple(params))

    return fetch_all_with_columns(query)


# =========================
# READ - ID ORQALI
# =========================

def get_patient_by_id(patient_id, clinic_id=None):
    if clinic_id is None:
        query = """
            SELECT *
            FROM patients
            WHERE id = %s
        """
        return fetch_one(query, (patient_id,))

    if not isinstance(clinic_id, int) or clinic_id <= 0:
        raise ValueError("Klinika ID noto'g'ri!")

    query = """
        SELECT *
        FROM patients
        WHERE id = %s
          AND clinic_id = %s
    """

    return fetch_one(query, (patient_id, clinic_id))


# =========================
# CREATE
# =========================

def create_patient(
    clinic_id,
    full_name,
    phone,
    telegram_id,
    birth_date
):
    if not isinstance(clinic_id, int) or clinic_id <= 0:
        raise ValueError("Bemor uchun klinika ID majburiy!")

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                INSERT INTO patients (
                    clinic_id,
                    full_name,
                    phone,
                    telegram_id,
                    birth_date
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
            """

            cursor.execute(
                query,
                (
                    clinic_id,
                    full_name,
                    phone,
                    telegram_id,
                    birth_date
                )
            )

            patient_id = cursor.fetchone()[0]
            connection.commit()

            return patient_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================
# UPDATE
# =========================

def update_patient(
    patient_id,
    clinic_id,
    full_name,
    phone,
    telegram_id,
    birth_date,
    scope_clinic_id=None
):
    if not isinstance(clinic_id, int) or clinic_id <= 0:
        raise ValueError("Klinika ID noto'g'ri!")

    if scope_clinic_id is not None:
        if not isinstance(scope_clinic_id, int) or scope_clinic_id <= 0:
            raise ValueError("Klinika ID noto'g'ri!")

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            # Platform Admin - klinikani ham o'zgartira oladi
            if scope_clinic_id is None:
                # Natijalari bor bemor boshqa klinikaga ko'chirilsa, natijalar
                # eski klinikada qolib, ma'lumotlar aralashib ketadi.
                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM patients p
                        JOIN patient_results r ON r.patient_id = p.id
                        WHERE p.id = %s
                          AND p.clinic_id <> %s
                    )
                    """,
                    (patient_id, clinic_id)
                )

                if cursor.fetchone()[0]:
                    raise ValueError(
                        "Bemorda tahlil natijalari bor, uni boshqa "
                        "klinikaga ko'chirib bo'lmaydi."
                    )

                query = """
                    UPDATE patients
                    SET
                        clinic_id = %s,
                        full_name = %s,
                        phone = %s,
                        telegram_id = %s,
                        birth_date = %s
                    WHERE id = %s
                """

                params = (
                    clinic_id,
                    full_name,
                    phone,
                    telegram_id,
                    birth_date,
                    patient_id
                )

            # Clinic Admin - faqat o'z klinikasi doirasida
            else:
                query = """
                    UPDATE patients
                    SET
                        full_name = %s,
                        phone = %s,
                        telegram_id = %s,
                        birth_date = %s
                    WHERE id = %s
                      AND clinic_id = %s
                """

                params = (
                    full_name,
                    phone,
                    telegram_id,
                    birth_date,
                    patient_id,
                    scope_clinic_id
                )

            cursor.execute(query, params)

            updated_rows = cursor.rowcount
            connection.commit()

            return updated_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================
# DELETE
# =========================

def delete_patient(patient_id, clinic_id=None):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            # Platform Admin - barcha klinikalardan
            if clinic_id is None:
                query = """
                    DELETE FROM patients
                    WHERE id = %s
                """
                params = (patient_id,)

            # Clinic Admin - faqat o'z klinikasidan
            else:
                if not isinstance(clinic_id, int) or clinic_id <= 0:
                    raise ValueError("Klinika ID noto'g'ri!")

                # Bemor o'chsa, natijalari ham o'chadi (ON DELETE CASCADE).
                # Ular orasida boshqa klinikaniki bo'lsa, ruxsat berilmaydi.
                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM patients p
                        JOIN patient_results r ON r.patient_id = p.id
                        WHERE p.id = %s
                          AND p.clinic_id = %s
                          AND r.clinic_id <> p.clinic_id
                    )
                    """,
                    (patient_id, clinic_id)
                )

                if cursor.fetchone()[0]:
                    raise ValueError(
                        "Bu bemorni o'chirib bo'lmaydi. "
                        "Platforma administratoriga murojaat qiling."
                    )

                query = """
                    DELETE FROM patients
                    WHERE id = %s
                      AND clinic_id = %s
                """
                params = (patient_id, clinic_id)

            cursor.execute(query, params)

            deleted_rows = cursor.rowcount
            connection.commit()

            return deleted_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
