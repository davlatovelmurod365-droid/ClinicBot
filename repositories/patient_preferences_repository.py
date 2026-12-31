
from database import fetch_one, execute_query


# =====================================
# BEMOR TILINI OLISH
# =====================================

def get_patient_language(clinic_id, telegram_id):

    query = """
        SELECT language
        FROM patient_preferences
        WHERE clinic_id = %s
          AND telegram_id = %s
    """

    result = fetch_one(
        query,
        (clinic_id, telegram_id)
    )

    return result[0] if result else None


# =====================================
# BEMOR TILINI SAQLASH
# =====================================

def save_patient_language(clinic_id, telegram_id, language):

    allowed_languages = ("uz", "uz_cyrl", "ru")

    if language not in allowed_languages:
        raise ValueError("Noto'g'ri til tanlandi!")

    query = """
        INSERT INTO patient_preferences (
            clinic_id,
            telegram_id,
            language
        )
        VALUES (%s, %s, %s)
        ON CONFLICT (clinic_id, telegram_id)
        DO UPDATE SET
            language = EXCLUDED.language,
            updated_at = CURRENT_TIMESTAMP
    """

    return execute_query(
        query,
        (clinic_id, telegram_id, language)
    )
