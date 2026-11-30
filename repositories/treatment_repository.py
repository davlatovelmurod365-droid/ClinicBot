from database import (
    fetch_all_with_columns,
    fetch_one,
    execute_query,
)


# =========================
# BARCHA MUOLAJALAR
# =========================

def get_all_treatment(clinic_id=None):
    """
    Platform admin: barcha klinikalar.
    Clinic admin: faqat o'z klinikasi.
    """

    if clinic_id is None:
        return fetch_all_with_columns(
            """
            SELECT *
            FROM treatment
            ORDER BY id
            """
        )

    return fetch_all_with_columns(
        """
        SELECT *
        FROM treatment
        WHERE clinic_id = %s
        ORDER BY id
        """,
        (clinic_id,)
    )


# =========================
# ID BO'YICHA MUOLAJANI OLISH
# =========================

def get_treatment_by_id(treatment_id, clinic_id=None):
    """
    clinic_id=None: platform admin
    clinic_id berilgan: faqat shu klinika
    """

    if clinic_id is None:
        return fetch_one(
            """
            SELECT *
            FROM treatment
            WHERE id = %s
            """,
            (treatment_id,)
        )

    return fetch_one(
        """
        SELECT *
        FROM treatment
        WHERE id = %s
          AND clinic_id = %s
        """,
        (treatment_id, clinic_id)
    )


# =========================
# MUOLAJА QO'SHISH
# =========================

def create_treatment(
    clinic_id,
    name,
    category,
    description,
    price,
    duration,
    preparation,
):
    return fetch_one(
        """
        INSERT INTO treatment (
            clinic_id,
            name,
            category,
            description,
            price,
            duration,
            preparation
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (
            clinic_id,
            name,
            category,
            description,
            price,
            duration,
            preparation,
        )
    )


# =========================
# MUOLAJANI TAHRIRLASH
# =========================

def update_treatment(
    treatment_id,
    clinic_id,
    name,
    category,
    description,
    price,
    duration,
    preparation,
):
    """
    Platform admin clinic_id=None bilan ishlaydi.
    Clinic admin esa clinic_id orqali cheklanadi.
    """

    if clinic_id is None:
        return execute_query(
            """
            UPDATE treatment
            SET
                name = %s,
                category = %s,
                description = %s,
                price = %s,
                duration = %s,
                preparation = %s
            WHERE id = %s
            """,
            (
                name,
                category,
                description,
                price,
                duration,
                preparation,
                treatment_id,
            )
        )

    return execute_query(
        """
        UPDATE treatment
        SET
            name = %s,
            category = %s,
            description = %s,
            price = %s,
            duration = %s,
            preparation = %s
        WHERE id = %s
          AND clinic_id = %s
        """,
        (
            name,
            category,
            description,
            price,
            duration,
            preparation,
            treatment_id,
            clinic_id,
        )
    )


# =========================
# MUOLAJANI O'CHIRISH
# =========================

def delete_treatment(treatment_id, clinic_id=None):
    """
    Platform admin: ID bo'yicha o'chiradi.
    Clinic admin: ID va clinic_id bo'yicha o'chiradi.
    """

    if clinic_id is None:
        return execute_query(
            """
            DELETE FROM treatment
            WHERE id = %s
            """,
            (treatment_id,)
        )

    return execute_query(
        """
        DELETE FROM treatment
        WHERE id = %s
          AND clinic_id = %s
        """,
        (treatment_id, clinic_id)
    )