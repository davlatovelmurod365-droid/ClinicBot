"""
Baza tuzilishidagi o'zgarishlar (migratsiyalar): db/migrations/*.sql

    python migrate.py                   nima qo'llanmaganini ko'rsatadi
    python migrate.py apply BAZA_NOMI   ularni qo'llaydi

Baza nomi adashib boshqa bazani o'zgartirmaslik uchun so'raladi: u .env
dagi DB_NAME bilan bir xil bo'lishi kerak. Avval nusxa oling: python backup.py

Hammasi bitta tranzaksiyada bajariladi: xato chiqsa, hech narsa o'zgarmaydi.
"""
import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parent / "db" / "migrations"


def pending_migrations(connection):
    exists = connection.execute(
        "SELECT to_regclass('public.schema_migrations')"
    ).fetchone()[0]
    applied = set()

    if exists:
        applied = {
            row[0] for row in connection.execute(
                "SELECT name FROM public.schema_migrations"
            )
        }

    return [
        file for file in sorted(FOLDER.glob("*.sql")) if file.name not in applied
    ]


def apply_migrations(connection):
    """Qo'llangan fayllar nomini qaytaradi."""
    with connection.transaction():
        # Ishlab turgan bot va panelni uzoq kutdirmaslik uchun.
        connection.execute("SET LOCAL lock_timeout = '5s'")
        # Ikki kishi bir vaqtda ishga tushirsa, navbat bilan bajariladi.
        connection.execute("SELECT pg_advisory_xact_lock(724001)")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS public.schema_migrations ("
            "name text PRIMARY KEY, "
            "applied_at timestamptz NOT NULL DEFAULT now())"
        )
        files = pending_migrations(connection)

        for file in files:
            connection.execute(file.read_text(encoding="utf-8"))
            connection.execute(
                "INSERT INTO public.schema_migrations (name) VALUES (%s)",
                (file.name,),
            )

    return [file.name for file in files]


def main(arguments):
    from config import DB_NAME
    from database import get_connection

    if arguments and (len(arguments) != 2 or arguments[0] != "apply"):
        raise SystemExit(__doc__)

    if arguments and arguments[1] != DB_NAME:
        raise SystemExit(
            f".env da {DB_NAME} bazasi turibdi, siz esa {arguments[1]} dedingiz. "
            "Hech narsa o'zgarmadi."
        )

    with get_connection() as connection:
        if arguments:
            names = apply_migrations(connection)
            print("Qo'llandi:", ", ".join(names) or "yangi o'zgarish yo'q")
        else:
            names = [file.name for file in pending_migrations(connection)]
            print(f"{DB_NAME}. Qo'llanmagan:", ", ".join(names) or "yo'q")


if __name__ == "__main__":
    main(sys.argv[1:])
