from database import (
    fetch_all_with_columns,
    fetch_one,
    execute_query,
)


# Barcha laboratoriya tahlillari
# Platform admin uchun
def get_all_laboratory(clinic_id=None):
    if clinic_id is None:
        return fetch_all_with_columns(
            """
            SELECT *
            FROM laboratory
            ORDER BY id
            """
        )

    return fetch_all_with_columns(
        """
        SELECT *
        FROM laboratory
        WHERE clinic_id = %s
        ORDER BY id
        """,
        (clinic_id,)
    )


# ID orqali laboratoriyani olish
def get_laboratory_by_id(laboratory_id, clinic_id=None):
    if clinic_id is None:
        return fetch_one(
            """
            SELECT *
            FROM laboratory
            WHERE id = %s
            """,
            (laboratory_id,)
        )

    return fetch_one(
        """
        SELECT *
        FROM laboratory
        WHERE id = %s
        AND clinic_id = %s
        """,
        (laboratory_id, clinic_id)
    )


# Yangi laboratoriya tahlili
def create_laboratory(
    clinic_id: int,
    name: str,
    category: str,
    description: str,
    price: float,
    preparation: str,
):
    return fetch_one(
        """
        INSERT INTO laboratory (
            clinic_id,
            name,
            category,
            description,
            price,
            preparation
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (
            clinic_id,
            name,
            category,
            description,
            price,
            preparation,
        )
    )


# Laboratoriya tahlilini tahrirlash
def update_laboratory(
    laboratory_id: int,
    clinic_id,
    name: str,
    category: str,
    description: str,
    price: float,
    preparation: str,
):
    if clinic_id is None:
        return execute_query(
            """
            UPDATE laboratory
            SET
                name = %s,
                category = %s,
                description = %s,
                price = %s,
                preparation = %s
            WHERE id = %s
            """,
            (
                name,
                category,
                description,
                price,
                preparation,
                laboratory_id,
            )
        )

    return execute_query(
        """
        UPDATE laboratory
        SET
            name = %s,
            category = %s,
            description = %s,
            price = %s,
            preparation = %s
        WHERE id = %s
        AND clinic_id = %s
        """,
        (
            name,
            category,
            description,
            price,
            preparation,
            laboratory_id,
            clinic_id,
        )
    )


# Laboratoriya tahlilini o'chirish
def delete_laboratory(laboratory_id: int, clinic_id=None):
    if clinic_id is None:
        return execute_query(
            """
            DELETE FROM laboratory
            WHERE id = %s
            """,
            (laboratory_id,)
        )

    return execute_query(
        """
        DELETE FROM laboratory
        WHERE id = %s
        AND clinic_id = %s
        """,
        (laboratory_id, clinic_id)
    )