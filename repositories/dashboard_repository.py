from database import fetch_one


def get_dashboard_stats(today, clinic_id=None):
    """
    Dashboard raqamlari. clinic_id=None faqat Platform Admin uchun:
    barcha klinikalar bo'yicha.
    """
    row = fetch_one(
        """
        SELECT
            (SELECT count(*) FROM appointments
             WHERE status IN ('pending', 'confirmed')
               AND appointment_date = %(today)s
               AND (%(clinic)s::int IS NULL OR clinic_id = %(clinic)s)),
            (SELECT count(*) FROM appointments
             WHERE status = 'pending'
               AND appointment_date >= %(today)s
               AND (%(clinic)s::int IS NULL OR clinic_id = %(clinic)s)),
            (SELECT count(*) FROM patients
             WHERE %(clinic)s::int IS NULL OR clinic_id = %(clinic)s),
            (SELECT count(*) FROM doctors
             WHERE %(clinic)s::int IS NULL OR clinic_id = %(clinic)s),
            (SELECT count(*) FROM clinics
             WHERE %(clinic)s::int IS NULL OR id = %(clinic)s),
            (SELECT count(*) FROM clinic_bot_settings
             WHERE is_bot_active AND bot_token_encrypted IS NOT NULL
               AND (%(clinic)s::int IS NULL OR clinic_id = %(clinic)s))
        """,
        {"today": today, "clinic": clinic_id},
    )

    return dict(zip(
        ("today", "pending", "patients", "doctors", "clinics", "bots"), row
    ))
