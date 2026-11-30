from database import fetch_all_with_columns, fetch_one, get_connection


# =========================
# DOCTORS - READ
# =========================

def get_all_doctors(clinic_id=None):
    if clinic_id is None:
        query = """
            SELECT
                id,
                clinic_id,
                full_name,
                specialty,
                experience,
                phone,
                working_days,
                working_hours,
                consultation_price,
                created_at
            FROM doctors
            ORDER BY id
        """

        columns, rows = fetch_all_with_columns(query)

    else:
        query = """
            SELECT
                id,
                clinic_id,
                full_name,
                specialty,
                experience,
                phone,
                working_days,
                working_hours,
                consultation_price,
                created_at
            FROM doctors
            WHERE clinic_id = %s
            ORDER BY id
        """

        columns, rows = fetch_all_with_columns(
            query,
            (clinic_id,)
        )

    return columns, rows


def get_doctor_by_id(doctor_id, clinic_id=None):
    if clinic_id is None:
        query = """
            SELECT *
            FROM doctors
            WHERE id = %s
        """

        return fetch_one(query, (doctor_id,))

    query = """
        SELECT *
        FROM doctors
        WHERE id = %s
          AND clinic_id = %s
    """

    return fetch_one(
        query,
        (doctor_id, clinic_id)
    )


def get_doctors_by_specialty(specialty, clinic_id=None):
    if clinic_id is None:
        query = """
            SELECT *
            FROM doctors
            WHERE specialty = %s
            ORDER BY id
        """

        columns, rows = fetch_all_with_columns(
            query,
            (specialty,)
        )

    else:
        query = """
            SELECT *
            FROM doctors
            WHERE specialty = %s
              AND clinic_id = %s
            ORDER BY id
        """

        columns, rows = fetch_all_with_columns(
            query,
            (specialty, clinic_id)
        )

    return columns, rows


def get_doctors_by_clinic(clinic_id):
    query = """
        SELECT *
        FROM doctors
        WHERE clinic_id = %s
        ORDER BY id
    """

    columns, rows = fetch_all_with_columns(
        query,
        (clinic_id,)
    )

    return columns, rows


# =========================
# DOCTORS - CREATE
# =========================

def create_doctor(
    clinic_id,
    full_name,
    specialty,
    experience,
    phone,
    working_days,
    working_hours,
    consultation_price
):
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
        RETURNING id
    """

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (
                    clinic_id,
                    full_name,
                    specialty,
                    experience,
                    phone,
                    working_days,
                    working_hours,
                    consultation_price
                )
            )

            doctor_id = cursor.fetchone()[0]
            connection.commit()

            return doctor_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================
# DOCTORS - UPDATE
# =========================

def update_doctor(
    doctor_id,
    full_name,
    specialty,
    experience,
    phone,
    working_days,
    working_hours,
    consultation_price,
    clinic_id=None
):
    if clinic_id is None:
        query = """
            UPDATE doctors
            SET
                full_name = %s,
                specialty = %s,
                experience = %s,
                phone = %s,
                working_days = %s,
                working_hours = %s,
                consultation_price = %s
            WHERE id = %s
        """

        params = (
            full_name,
            specialty,
            experience,
            phone,
            working_days,
            working_hours,
            consultation_price,
            doctor_id
        )

    else:
        query = """
            UPDATE doctors
            SET
                full_name = %s,
                specialty = %s,
                experience = %s,
                phone = %s,
                working_days = %s,
                working_hours = %s,
                consultation_price = %s
            WHERE id = %s
              AND clinic_id = %s
        """

        params = (
            full_name,
            specialty,
            experience,
            phone,
            working_days,
            working_hours,
            consultation_price,
            doctor_id,
            clinic_id
        )

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)

            connection.commit()

            return cursor.rowcount

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================
# DOCTORS - DELETE
# =========================

def delete_doctor(doctor_id, clinic_id=None):
    if clinic_id is None:
        query = """
            DELETE FROM doctors
            WHERE id = %s
        """

        params = (doctor_id,)

    else:
        query = """
            DELETE FROM doctors
            WHERE id = %s
              AND clinic_id = %s
        """

        params = (doctor_id, clinic_id)

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            connection.commit()

            return cursor.rowcount

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()