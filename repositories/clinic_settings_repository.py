import logging

from database import fetch_one, get_connection
from security import encrypt_token, hash_token, decrypt_token
from psycopg.types.json import Jsonb

logger = logging.getLogger(__name__)

# =========================
# BARCHA FAOL KLINIKA BOTLARINI OLISH
# =========================

def get_active_clinic_bots():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                SELECT
                    clinic_id,
                    bot_token_encrypted,
                    bot_username
                FROM clinic_bot_settings
                WHERE is_bot_active = TRUE
                  AND bot_token_encrypted IS NOT NULL
            """

            cursor.execute(query)
            rows = cursor.fetchall()

            bots = []

            for row in rows:
                clinic_id = row[0]
                encrypted_token = row[1]
                bot_username = row[2]

                # Bitta klinika tokeni ochilmasa, qolgan botlar ishlayveradi.
                try:
                    token = decrypt_token(encrypted_token)
                except Exception:
                    logger.error(
                        "Bot tokenini ochib bo'lmadi. Clinic ID: %s", clinic_id
                    )
                    continue

                bots.append({
                    "clinic_id": clinic_id,
                    "token": token,
                    "bot_username": bot_username
                })

            return bots

    finally:
        connection.close()

# =========================
# KLINIKA MA'LUMOTLARINI OLISH
# =========================

def get_clinic_settings(clinic_id):
    query = """
        SELECT
            id,
            name,
            phone,
            address,
            working_hours,
            created_at,
            latitude,
            longitude,
            landmark,
            google_maps_url,
            yandex_maps_url
        FROM clinics
        WHERE id = %s
    """

    return fetch_one(query, (clinic_id,))



# =========================
# BOT SOZLAMALARINI OLISH
# =========================

def get_clinic_bot_settings(clinic_id):
    query = """
        SELECT *
        FROM clinic_bot_settings
        WHERE clinic_id = %s
    """

    return fetch_one(query, (clinic_id,))


# =========================
# DEFAULT BOT SOZLAMALARINI YARATISH
# =========================

def create_default_bot_settings(clinic_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                INSERT INTO clinic_bot_settings (clinic_id)
                VALUES (%s)
                ON CONFLICT (clinic_id)
                DO UPDATE SET clinic_id = EXCLUDED.clinic_id
                RETURNING id
            """

            cursor.execute(query, (clinic_id,))
            result = cursor.fetchone()

            connection.commit()

            return result[0] if result else None

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================
# BOT SOZLAMALARINI YANGILASH
# =========================

def update_bot_settings(
    clinic_id,
    welcome_message,
    enabled_buttons,
    button_order,
    bot_username,
    is_bot_active
):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                UPDATE clinic_bot_settings
                SET
                    welcome_message = %s,
                    enabled_buttons = %s,
                    button_order = %s,
                    bot_username = %s,
                    is_bot_active = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE clinic_id = %s
            """

            cursor.execute(
                query,
                (
                    welcome_message,
                    Jsonb(enabled_buttons),
                    Jsonb(button_order),
                    bot_username,
                    is_bot_active,
                    clinic_id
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


# =========================
# BOT MENYUSINI SAQLASH
# =========================

def update_bot_menu_settings(
    clinic_id,
    enabled_buttons,
    button_order
):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                UPDATE clinic_bot_settings
                SET
                    enabled_buttons = %s,
                    button_order = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE clinic_id = %s
            """

            cursor.execute(
                query,
                (
                    Jsonb(enabled_buttons),
                    Jsonb(button_order),
                    clinic_id
                )
            )

            connection.commit()

            return cursor.rowcount

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================
# TOKEN BOSHQA KLINIKADA BORLIGINI TEKSHIRISH
# =========================

def is_bot_token_used_by_another_clinic(clinic_id, token):
    token_hash = hash_token(token)

    query = """
        SELECT EXISTS (
            SELECT 1
            FROM clinic_bot_settings
            WHERE bot_token_hash = %s
              AND clinic_id != %s
        )
    """

    result = fetch_one(query, (token_hash, clinic_id))

    return result[0] if result else False


# =========================
# TELEGRAM BOT TOKENINI SAQLASH
# =========================

def save_clinic_bot_token(
    clinic_id,
    token,
    bot_username
):
    encrypted_token = encrypt_token(token)
    token_hash = hash_token(token)

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                UPDATE clinic_bot_settings
                SET
                    bot_token_encrypted = %s,
                    bot_token_hash = %s,
                    bot_username = %s,
                    is_bot_active = TRUE,
                    updated_at = CURRENT_TIMESTAMP
                WHERE clinic_id = %s
            """

            cursor.execute(
                query,
                (
                    encrypted_token,
                    token_hash,
                    bot_username,
                    clinic_id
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


# =========================
# TELEGRAM BOTNI UZISH
# =========================

def disconnect_clinic_bot(clinic_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                UPDATE clinic_bot_settings
                SET
                    bot_token_encrypted = NULL,
                    bot_token_hash = NULL,
                    bot_username = NULL,
                    is_bot_active = FALSE,
                    updated_at = CURRENT_TIMESTAMP
                WHERE clinic_id = %s
            """

            cursor.execute(query, (clinic_id,))

            connection.commit()

            return cursor.rowcount

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

        # =========================
        # KLINIKA MENYUSI SOZLAMALARINI OLISH
        # =========================

def get_clinic_menu_settings(clinic_id):
        query = """
                SELECT enabled_buttons, button_order
                FROM clinic_bot_settings
                WHERE clinic_id = %s \
                """

        result = fetch_one(query, (clinic_id,))

        if not result:
            default_buttons = [
                "doctors",
                "diagnostics",
                "laboratory",
                "treatment",
                "operations",
                "patient_results",
                "clinic_info"
            ]

            return {
                "enabled_buttons": default_buttons,
                "button_order": default_buttons
            }

        return {
            "enabled_buttons": result[0] or [],
            "button_order": result[1] or []
        }
# =========================
# KLINIKA AI HOLATINI OLISH
# =========================

def get_clinic_ai_status(clinic_id):
    query = """
        SELECT ai_enabled
        FROM clinic_bot_settings
        WHERE clinic_id = %s
    """

    result = fetch_one(query, (clinic_id,))

    if not result:
        return False

    return result[0]

# =========================
# KLINIKA AI HOLATINI O'ZGARTIRISH
# =========================

def update_clinic_ai_status(clinic_id, ai_enabled):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                UPDATE clinic_bot_settings
                SET
                    ai_enabled = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE clinic_id = %s
            """

            cursor.execute(
                query,
                (ai_enabled, clinic_id)
            )

            updated_rows = cursor.rowcount

            connection.commit()

            return updated_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    # =========================
    # KLINIKA ADMIN AI HOLATINI OLISH
    # =========================


def get_clinic_admin_ai_status(clinic_id):
    query = """
            SELECT clinic_ai_enabled
            FROM clinic_bot_settings
            WHERE clinic_id = %s \
            """

    result = fetch_one(query, (clinic_id,))

    if not result:
        return False

    return result[0]

    # =========================
    # KLINIKA ADMIN AI HOLATINI O'ZGARTIRISH
    # =========================


def update_clinic_admin_ai_status(clinic_id, ai_enabled):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                    UPDATE clinic_bot_settings
                    SET clinic_ai_enabled = %s,
                        updated_at        = CURRENT_TIMESTAMP
                    WHERE clinic_id = %s \
                    """

            cursor.execute(query, (ai_enabled, clinic_id))

            updated_rows = cursor.rowcount
            connection.commit()

            return updated_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()