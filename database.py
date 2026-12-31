import psycopg

from config import (
    DB_HOST,
    DB_PORT,
    DB_NAME,
    DB_USER,
    DB_PASSWORD,
)


# PostgreSQL bilan ulanish
def get_connection():
    return psycopg.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        # Baza javob bermasa, dastur uzoq qotib qolmasligi uchun
        connect_timeout=5,
    )


# SELECT - barcha qatorlarni olish
def fetch_all(query, params=None):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()

    finally:
        connection.close()


# SELECT - bitta qatorni olish
# INSERT ... RETURNING uchun ham ishlatiladi
def fetch_one(query, params=None):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            result = cursor.fetchone()

        connection.commit()
        return result

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# SELECT - ustun nomlari va qatorlarni olish
def fetch_all_with_columns(query, params=None):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)

            columns = [
                column[0]
                for column in cursor.description
            ]

            rows = cursor.fetchall()

            return columns, rows

    finally:
        connection.close()


# INSERT, UPDATE, DELETE
# Natija qatorlarini kutmaydi
def execute_query(query, params=None):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            affected_rows = cursor.rowcount

        connection.commit()
        return affected_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()