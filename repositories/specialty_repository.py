from database import fetch_all_with_columns, fetch_one, get_connection


# 1. Barcha mutaxassisliklarni olish
def get_all_specialties(clinic_id=None):
    if clinic_id is None:
        query = """
            SELECT *
            FROM specialties
            ORDER BY id
        """
        return fetch_all_with_columns(query)

    query = """
        SELECT *
        FROM specialties
        WHERE clinic_id = %s
        ORDER BY id
    """

    return fetch_all_with_columns(query, (clinic_id,))


# 2. Klinikaga tegishli mutaxassisliklar
def get_specialties_by_clinic(clinic_id):
    return get_all_specialties(clinic_id)


# 3. ID orqali mutaxassislik olish
def get_specialty_by_id(specialty_id, clinic_id=None):
    if clinic_id is None:
        query = """
            SELECT *
            FROM specialties
            WHERE id = %s
        """
        return fetch_one(query, (specialty_id,))

    query = """
        SELECT *
        FROM specialties
        WHERE id = %s AND clinic_id = %s
    """

    return fetch_one(query, (specialty_id, clinic_id))


# 4. Yangi mutaxassislik qo'shish
def create_specialty(clinic_id, name):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                INSERT INTO specialties (clinic_id, name)
                VALUES (%s, %s)
                RETURNING id
            """

            cursor.execute(query, (clinic_id, name))
            specialty_id = cursor.fetchone()[0]
            connection.commit()

            return specialty_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# 5. Mutaxassislikni tahrirlash
def update_specialty(specialty_id, clinic_id, name):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            if clinic_id is None:
                query = """
                    UPDATE specialties
                    SET name = %s
                    WHERE id = %s
                """
                cursor.execute(query, (name, specialty_id))

            else:
                query = """
                    UPDATE specialties
                    SET name = %s
                    WHERE id = %s AND clinic_id = %s
                """
                cursor.execute(query, (name, specialty_id, clinic_id))

            updated_rows = cursor.rowcount
            connection.commit()

            return updated_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# 6. Mutaxassislikni o'chirish
def delete_specialty(specialty_id, clinic_id=None):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            if clinic_id is None:
                query = """
                    DELETE FROM specialties
                    WHERE id = %s
                """
                cursor.execute(query, (specialty_id,))

            else:
                query = """
                    DELETE FROM specialties
                    WHERE id = %s AND clinic_id = %s
                """
                cursor.execute(query, (specialty_id, clinic_id))

            deleted_rows = cursor.rowcount
            connection.commit()

            return deleted_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()