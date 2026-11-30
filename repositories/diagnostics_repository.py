from database import fetch_all_with_columns, fetch_one, get_connection


# =========================
# DIAGNOSTICS - READ
# =========================

def get_all_diagnostics(clinic_id=None):
    if clinic_id is None:
        query = """
            SELECT *
            FROM diagnostics
            ORDER BY id
        """
        columns, rows = fetch_all_with_columns(query)
    else:
        query = """
            SELECT *
            FROM diagnostics
            WHERE clinic_id = %s
            ORDER BY id
        """
        columns, rows = fetch_all_with_columns(query, (clinic_id,))

    return columns, rows


def get_diagnostics_by_clinic(clinic_id):
    return get_all_diagnostics(clinic_id=clinic_id)


def get_diagnostic_by_id(diagnostic_id, clinic_id=None):
    if clinic_id is None:
        query = """
            SELECT *
            FROM diagnostics
            WHERE id = %s
        """
        return fetch_one(query, (diagnostic_id,))

    query = """
        SELECT *
        FROM diagnostics
        WHERE id = %s
          AND clinic_id = %s
    """
    return fetch_one(query, (diagnostic_id, clinic_id))


# =========================
# DIAGNOSTICS - CREATE
# =========================

def create_diagnostic(
    clinic_id,
    name,
    category,
    description,
    price,
    preparation
):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                INSERT INTO diagnostics (
                    clinic_id,
                    name,
                    category,
                    description,
                    price,
                    preparation
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
            """

            cursor.execute(
                query,
                (
                    clinic_id,
                    name,
                    category,
                    description,
                    price,
                    preparation
                )
            )

            diagnostic_id = cursor.fetchone()[0]
            connection.commit()

            return diagnostic_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================
# DIAGNOSTICS - UPDATE
# =========================

def update_diagnostic(
    diagnostic_id,
    name,
    category,
    description,
    price,
    preparation,
    clinic_id=None
):
    if clinic_id is None:
        query = """
            UPDATE diagnostics
            SET
                name = %s,
                category = %s,
                description = %s,
                price = %s,
                preparation = %s
            WHERE id = %s
        """

        params = (
            name,
            category,
            description,
            price,
            preparation,
            diagnostic_id
        )

    else:
        query = """
            UPDATE diagnostics
            SET
                name = %s,
                category = %s,
                description = %s,
                price = %s,
                preparation = %s
            WHERE id = %s
              AND clinic_id = %s
        """

        params = (
            name,
            category,
            description,
            price,
            preparation,
            diagnostic_id,
            clinic_id
        )

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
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
# DIAGNOSTICS - DELETE
# =========================

def delete_diagnostic(diagnostic_id, clinic_id=None):
    if clinic_id is None:
        query = """
            DELETE FROM diagnostics
            WHERE id = %s
        """
        params = (diagnostic_id,)

    else:
        query = """
            DELETE FROM diagnostics
            WHERE id = %s
              AND clinic_id = %s
        """
        params = (diagnostic_id, clinic_id)

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)

            deleted_rows = cursor.rowcount
            connection.commit()

            return deleted_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()