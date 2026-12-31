
from database import fetch_all_with_columns, fetch_one, get_connection


# Natija faqat bemori ham shu klinikada bo'lsa ko'rinadi va o'zgaradi.
# Bemori boshqa klinikaga o'tib qolgan natijani hech bir klinika admini
# ko'rmaydi, uni faqat Platform Admin tuzata oladi.
OWN_PATIENT = """
    AND EXISTS (
        SELECT 1
        FROM patients p
        WHERE p.id = patient_results.patient_id
          AND p.clinic_id = patient_results.clinic_id
    )
"""


# =========================
# READ - BARCHA NATIJALAR
# =========================

def get_all_patient_results(clinic_id=None):

    if clinic_id is None:
        query = """
            SELECT *, (
                SELECT p.full_name
                FROM patients p
                WHERE p.id = patient_results.patient_id
            ) AS patient_name
            FROM patient_results
            ORDER BY id DESC
        """

        return fetch_all_with_columns(query)

    query = """
        SELECT *, (
                SELECT p.full_name
                FROM patients p
                WHERE p.id = patient_results.patient_id
            ) AS patient_name
        FROM patient_results
        WHERE clinic_id = %s
    """ + OWN_PATIENT + " ORDER BY id DESC"

    return fetch_all_with_columns(query, (clinic_id,))


# =========================
# READ - BEMOR NATIJALARI
# =========================

def get_results_by_patient(patient_id, clinic_id=None):

    if clinic_id is None:
        query = """
            SELECT *
            FROM patient_results
            WHERE patient_id = %s
            ORDER BY result_date DESC, id DESC
        """

        return fetch_all_with_columns(
            query,
            (patient_id,)
        )

    query = """
        SELECT *
        FROM patient_results
        WHERE patient_id = %s
          AND clinic_id = %s
    """ + OWN_PATIENT + " ORDER BY result_date DESC, id DESC"

    return fetch_all_with_columns(
        query,
        (patient_id, clinic_id)
    )


# =========================
# READ - ID ORQALI
# =========================

def get_patient_result_by_id(result_id, clinic_id=None):

    if clinic_id is None:
        query = """
            SELECT *
            FROM patient_results
            WHERE id = %s
        """

        return fetch_one(query, (result_id,))

    query = """
        SELECT *
        FROM patient_results
        WHERE id = %s
          AND clinic_id = %s
    """ + OWN_PATIENT

    return fetch_one(
        query,
        (result_id, clinic_id)
    )


# =========================
# CREATE
# =========================

def create_patient_result(
    clinic_id,
    patient_id,
    test_name,
    result_text,
    result_date,
    doctor_name
):

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            # Bemor shu klinikaga tegishli ekanini tekshirish
            cursor.execute(
                """
                SELECT id
                FROM patients
                WHERE id = %s
                  AND clinic_id = %s
                """,
                (patient_id, clinic_id)
            )

            patient = cursor.fetchone()

            if not patient:
                raise ValueError(
                    "Bemor ushbu klinikaga tegishli emas!"
                )

            cursor.execute(
                """
                INSERT INTO patient_results (
                    clinic_id,
                    patient_id,
                    test_name,
                    result_text,
                    result_date,
                    doctor_name
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    clinic_id,
                    patient_id,
                    test_name,
                    result_text,
                    result_date,
                    doctor_name
                )
            )

            result_id = cursor.fetchone()[0]

            connection.commit()

            return result_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================
# UPDATE
# =========================

def update_patient_result(
    result_id,
    clinic_id,
    patient_id,
    test_name,
    result_text,
    result_date,
    doctor_name,
    scope_clinic_id=None
):

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            # Tanlangan bemor klinikaga tegishlimi?
            cursor.execute(
                """
                SELECT id
                FROM patients
                WHERE id = %s
                  AND clinic_id = %s
                """,
                (patient_id, clinic_id)
            )

            patient = cursor.fetchone()

            if not patient:
                raise ValueError(
                    "Bemor tanlangan klinikaga tegishli emas!"
                )

            # Platform Admin
            if scope_clinic_id is None:

                query = """
                    UPDATE patient_results
                    SET
                        clinic_id = %s,
                        patient_id = %s,
                        test_name = %s,
                        result_text = %s,
                        result_date = %s,
                        doctor_name = %s
                    WHERE id = %s
                """

                params = (
                    clinic_id,
                    patient_id,
                    test_name,
                    result_text,
                    result_date,
                    doctor_name,
                    result_id
                )

            # Clinic Admin
            else:

                query = """
                    UPDATE patient_results
                    SET
                        patient_id = %s,
                        test_name = %s,
                        result_text = %s,
                        result_date = %s,
                        doctor_name = %s
                    WHERE id = %s
                      AND clinic_id = %s
                """ + OWN_PATIENT

                params = (
                    patient_id,
                    test_name,
                    result_text,
                    result_date,
                    doctor_name,
                    result_id,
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

def delete_patient_result(result_id, clinic_id=None):

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            if clinic_id is None:

                query = """
                    DELETE FROM patient_results
                    WHERE id = %s
                """

                params = (result_id,)

            else:

                query = """
                    DELETE FROM patient_results
                    WHERE id = %s
                      AND clinic_id = %s
                """ + OWN_PATIENT

                params = (result_id, clinic_id)

            cursor.execute(query, params)

            deleted_rows = cursor.rowcount

            connection.commit()

            return deleted_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
