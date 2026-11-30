
from database import fetch_all_with_columns, fetch_one, get_connection


# =========================
# ADMIN USERS
# =========================

# 1. Adminlar ro'yxati
def get_all_admins():
    query = """
        SELECT
            a.id,
            a.clinic_id,
            c.name AS clinic_name,
            a.full_name,
            a.username,
            a.role,
            a.phone,
            a.is_active,
            a.created_at
        FROM admin_users a
        LEFT JOIN clinics c ON a.clinic_id = c.id
        ORDER BY a.id
    """
    return fetch_all_with_columns(query)


# 2. Bitta admin
def get_admin_by_id(admin_id):
    query = """
        SELECT
            id,
            clinic_id,
            full_name,
            username,
            password_hash,
            role,
            phone,
            is_active,
            created_at
        FROM admin_users
        WHERE id = %s
    """
    return fetch_one(query, (admin_id,))


# 3. Login tekshirish
def username_exists(username, exclude_admin_id=None):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            if exclude_admin_id is None:
                cursor.execute(
                    """
                    SELECT id
                    FROM admin_users
                    WHERE LOWER(username) = LOWER(%s)
                    """,
                    (username,)
                )
            else:
                cursor.execute(
                    """
                    SELECT id
                    FROM admin_users
                    WHERE LOWER(username) = LOWER(%s)
                      AND id != %s
                    """,
                    (username, exclude_admin_id)
                )

            return cursor.fetchone() is not None

    finally:
        connection.close()


# 4. Admin yaratish
def create_admin(
    clinic_id,
    full_name,
    username,
    password_hash,
    role,
    phone,
    is_active=True
):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO admin_users (
                    clinic_id,
                    full_name,
                    username,
                    password_hash,
                    role,
                    phone,
                    is_active
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    clinic_id,
                    full_name,
                    username,
                    password_hash,
                    role,
                    phone,
                    is_active
                )
            )

            admin_id = cursor.fetchone()[0]
            connection.commit()
            return admin_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# 5. Faol Platform Adminlarni bloklab tekshirish
def lock_active_platform_admins(cursor):
    cursor.execute(
        """
        SELECT id
        FROM admin_users
        WHERE role = 'platform_admin'
          AND is_active = TRUE
        ORDER BY id
        FOR UPDATE
        """
    )

    return cursor.fetchall()


# 6. Admin tahrirlash
def update_admin(
    admin_id,
    clinic_id,
    full_name,
    username,
    role,
    phone,
    is_active,
    password_hash=None
):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            # Faol Platform Adminlarni bloklash
            lock_active_platform_admins(cursor)

            cursor.execute(
                """
                SELECT role, is_active
                FROM admin_users
                WHERE id = %s
                FOR UPDATE
                """,
                (admin_id,)
            )

            current_admin = cursor.fetchone()

            if current_admin is None:
                connection.rollback()
                return 0

            old_role, old_is_active = current_admin

            removing_active_platform_admin = (
                old_role == "platform_admin"
                and old_is_active
                and (role != "platform_admin" or not is_active)
            )

            if removing_active_platform_admin:
                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM admin_users
                    WHERE role = 'platform_admin'
                      AND is_active = TRUE
                    """
                )

                active_count = cursor.fetchone()[0]

                if active_count <= 1:
                    raise ValueError(
                        "Oxirgi faol Platform Admin rolini "
                        "o'zgartirish yoki deaktiv qilish mumkin emas!"
                    )

            if password_hash:
                cursor.execute(
                    """
                    UPDATE admin_users
                    SET
                        clinic_id = %s,
                        full_name = %s,
                        username = %s,
                        password_hash = %s,
                        role = %s,
                        phone = %s,
                        is_active = %s
                    WHERE id = %s
                    """,
                    (
                        clinic_id,
                        full_name,
                        username,
                        password_hash,
                        role,
                        phone,
                        is_active,
                        admin_id
                    )
                )
            else:
                cursor.execute(
                    """
                    UPDATE admin_users
                    SET
                        clinic_id = %s,
                        full_name = %s,
                        username = %s,
                        role = %s,
                        phone = %s,
                        is_active = %s
                    WHERE id = %s
                    """,
                    (
                        clinic_id,
                        full_name,
                        username,
                        role,
                        phone,
                        is_active,
                        admin_id
                    )
                )

            updated_rows = cursor.rowcount
            connection.commit()
            return updated_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# 7. Admin o'chirish
def delete_admin(admin_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            # Faol Platform Adminlarni bloklash
            lock_active_platform_admins(cursor)

            cursor.execute(
                """
                SELECT role, is_active
                FROM admin_users
                WHERE id = %s
                FOR UPDATE
                """,
                (admin_id,)
            )

            admin = cursor.fetchone()

            if admin is None:
                connection.rollback()
                return 0

            role, is_active = admin

            if role == "platform_admin" and is_active:
                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM admin_users
                    WHERE role = 'platform_admin'
                      AND is_active = TRUE
                    """
                )

                active_count = cursor.fetchone()[0]

                if active_count <= 1:
                    raise ValueError(
                        "Oxirgi faol Platform Adminni "
                        "o'chirib bo'lmaydi!"
                    )

            cursor.execute(
                """
                DELETE FROM admin_users
                WHERE id = %s
                """,
                (admin_id,)
            )

            deleted_rows = cursor.rowcount
            connection.commit()
            return deleted_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
