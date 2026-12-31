
from database import fetch_all_with_columns, fetch_one, get_connection


# 1. Barcha klinikalarni olish (READ)
def get_all_clinics():
    query = """
        SELECT *
        FROM clinics
        ORDER BY id
    """

    columns, rows = fetch_all_with_columns(query)
    return columns, rows


# 2. ID orqali klinikani olish (READ)
def get_clinic_by_id(clinic_id):
    query = """
        SELECT *
        FROM clinics
        WHERE id = %s
    """

    return fetch_one(query, (clinic_id,))


# 3. Yangi klinika qo'shish (CREATE)
def create_clinic(
    name,
    phone,
    address,
    working_hours,
    landmark=None,
    google_maps_url=None,
    yandex_maps_url=None,
    latitude=None,
    longitude=None
):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                INSERT INTO clinics (
                    name,
                    phone,
                    address,
                    working_hours,
                    landmark,
                    google_maps_url,
                    yandex_maps_url,
                    latitude,
                    longitude
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """

            cursor.execute(
                query,
                (
                    name,
                    phone,
                    address,
                    working_hours,
                    landmark,
                    google_maps_url,
                    yandex_maps_url,
                    latitude,
                    longitude
                )
            )

            clinic_id = cursor.fetchone()[0]
            connection.commit()

            return clinic_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# 4. Klinikani tahrirlash (UPDATE)
def update_clinic(
    clinic_id,
    name,
    phone,
    address,
    working_hours,
    landmark=None,
    google_maps_url=None,
    yandex_maps_url=None,
    latitude=None,
    longitude=None
):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            query = """
                UPDATE clinics
                SET
                    name = %s,
                    phone = %s,
                    address = %s,
                    working_hours = %s,
                    landmark = %s,
                    google_maps_url = %s,
                    yandex_maps_url = %s,
                    latitude = %s,
                    longitude = %s
                WHERE id = %s
            """

            cursor.execute(
                query,
                (
                    name,
                    phone,
                    address,
                    working_hours,
                    landmark,
                    google_maps_url,
                    yandex_maps_url,
                    latitude,
                    longitude,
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


# 5. Klinikani o'chirish (DELETE)
def delete_clinic(clinic_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            # Klinika o'chsa, bemorlar va tahlil natijalari ham bazadan
            # avtomatik o'chib ketadi (ON DELETE CASCADE). Shu sababli
            # bemorlari bor klinikani o'chirishga ruxsat berilmaydi.
            cursor.execute(
                "SELECT EXISTS (SELECT 1 FROM patients WHERE clinic_id = %s)",
                (clinic_id,)
            )

            if cursor.fetchone()[0]:
                raise ValueError(
                    "Bu klinikada bemorlar mavjud, uni o'chirib bo'lmaydi."
                )

            query = """
                DELETE FROM clinics
                WHERE id = %s
            """

            cursor.execute(query, (clinic_id,))

            deleted_rows = cursor.rowcount
            connection.commit()

            return deleted_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
