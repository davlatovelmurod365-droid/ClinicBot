from database import (
    fetch_all_with_columns,
    fetch_one,
    execute_query,
)


# =========================
# OPERATSIYALAR RO'YXATI
# =========================

def get_all_operations(clinic_id=None):

    if clinic_id is None:
        query = """
            SELECT *
            FROM operations
            ORDER BY id;
        """
        return fetch_all_with_columns(query)

    query = """
        SELECT *
        FROM operations
        WHERE clinic_id = %s
        ORDER BY id;
    """

    return fetch_all_with_columns(query, (clinic_id,))


# =========================
# ID BO'YICHA OPERATSIYA
# =========================

def get_operation_by_id(operation_id, clinic_id=None):

    if clinic_id is None:
        query = """
            SELECT *
            FROM operations
            WHERE id = %s;
        """
        return fetch_one(query, (operation_id,))

    query = """
        SELECT *
        FROM operations
        WHERE id = %s AND clinic_id = %s;
    """

    return fetch_one(query, (operation_id, clinic_id))


# =========================
# YANGI OPERATSIYA
# =========================

def create_operation(
    clinic_id,
    name,
    category,
    description,
    price,
    duration,
    preparation,
):

    query = """
        INSERT INTO operations (
            clinic_id,
            name,
            category,
            description,
            price,
            duration,
            preparation
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id;
    """

    return fetch_one(
        query,
        (
            clinic_id,
            name,
            category,
            description,
            price,
            duration,
            preparation,
        ),
    )


# =========================
# TAHRIRLASH
# =========================

def update_operation(
    operation_id,
    clinic_id,
    name,
    category,
    description,
    price,
    duration,
    preparation,
    scope_clinic_id=None,
):

    if scope_clinic_id is None:

        query = """
            UPDATE operations
            SET
                clinic_id = %s,
                name = %s,
                category = %s,
                description = %s,
                price = %s,
                duration = %s,
                preparation = %s
            WHERE id = %s;
        """

        params = (
            clinic_id,
            name,
            category,
            description,
            price,
            duration,
            preparation,
            operation_id,
        )

    else:

        query = """
            UPDATE operations
            SET
                name = %s,
                category = %s,
                description = %s,
                price = %s,
                duration = %s,
                preparation = %s
            WHERE id = %s AND clinic_id = %s;
        """

        params = (
            name,
            category,
            description,
            price,
            duration,
            preparation,
            operation_id,
            scope_clinic_id,
        )

    return execute_query(query, params)


# =========================
# O'CHIRISH
# =========================

def delete_operation(operation_id, clinic_id=None):

    if clinic_id is None:

        query = """
            DELETE FROM operations
            WHERE id = %s;
        """

        return execute_query(query, (operation_id,))

    query = """
        DELETE FROM operations
        WHERE id = %s AND clinic_id = %s;
    """

    return execute_query(query, (operation_id, clinic_id))