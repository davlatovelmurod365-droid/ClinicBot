"""
Bazaning zaxira nusxasi (backup).

Nusxa olish:
    python backup.py

Nusxani tiklash (har doim YANGI bazaga, mavjud baza ustiga yozilmaydi):
    python backup.py restore backups/FAYL.dump yangi_baza_nomi

.env dagi ixtiyoriy sozlamalar:
    BACKUP_DIR   nusxalar papkasi (yaxshisi, boshqa disk)
    PG_BIN       pg_dump turgan papka, avtomatik topilmasa

DIQQAT: nusxada bemorlar ma'lumoti bor, uni begona joyga yubormang.
ENCRYPTION_KEY nusxaga kirmaydi. Uni alohida xavfsiz joyda saqlang,
aks holda bot tokenlarini ochib bo'lmaydi.
"""
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import psycopg
from psycopg import sql

import config

KEEP = 14  # shuncha oxirgi nusxa saqlanadi


def backup_dir():
    return Path(os.getenv("BACKUP_DIR") or config.BASE_DIR / "backups")


def find_tool(name):
    """pg_dump yoki pg_restore dasturini topadi."""
    folder = os.getenv("PG_BIN")
    found = shutil.which(name, path=folder) if folder else shutil.which(name)

    if found:
        return found

    # Windows'da PostgreSQL odatda PATH ga qo'shilmaydi.
    installed = Path(os.getenv("ProgramFiles", "C:/Program Files"))
    versions = sorted(
        installed.glob(f"PostgreSQL/*/bin/{name}.exe"),
        key=lambda path: float(re.sub(r"[^0-9.]", "", path.parts[-3]) or 0),
    )

    if not versions:
        raise SystemExit(f"{name} topilmadi. .env da PG_BIN ni ko'rsating.")

    return str(versions[-1])


def run_tool(name, *arguments):
    # Parol buyruq qatorida emas, muhit o'zgaruvchisida uzatiladi.
    environment = {**os.environ, "PGPASSWORD": config.DB_PASSWORD or ""}
    result = subprocess.run(
        [find_tool(name), *map(str, arguments)],
        env=environment, capture_output=True, text=True, errors="replace",
    )

    if result.returncode != 0:
        raise SystemExit(f"{name} xatosi:\n{result.stderr}")

    return result.stdout


def connection_arguments():
    return ("-h", config.DB_HOST, "-p", config.DB_PORT, "-U", config.DB_USER)


def create_backup():
    folder = backup_dir()
    folder.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = folder / f"{config.DB_NAME}_{stamp}.dump"
    unfinished = target.with_suffix(".tmp")

    try:
        run_tool("pg_dump", *connection_arguments(), "-Fc",
                 "-f", unfinished, config.DB_NAME)
        # Fayl to'liq yozilganini tekshiramiz: ichida jadvallar bo'lishi kerak.
        if "TABLE DATA" not in run_tool("pg_restore", "--list", unfinished):
            raise SystemExit("Nusxa bo'sh chiqdi, saqlanmadi.")
        unfinished.rename(target)
    finally:
        unfinished.unlink(missing_ok=True)

    # Eskilari faqat yangi nusxa tayyor bo'lgandan keyin o'chadi va
    # faqat shu dastur yaratgan nomdagi fayllar.
    pattern = re.compile(rf"{re.escape(config.DB_NAME)}_\d{{8}}_\d{{6}}\.dump")
    own_files = sorted(
        path for path in folder.iterdir() if pattern.fullmatch(path.name)
    )
    for old in own_files[:-KEEP]:
        old.unlink()

    return target


def restore_backup(file, new_database):
    if not Path(file).is_file():
        raise SystemExit(f"Fayl topilmadi: {file}")

    with psycopg.connect(
        host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER,
        password=config.DB_PASSWORD, dbname="postgres", autocommit=True,
    ) as connection:
        try:
            connection.execute(
                sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(
                    sql.Identifier(new_database)
                )
            )
        except psycopg.errors.DuplicateDatabase:
            raise SystemExit(
                f"{new_database} bazasi bor. Boshqa nom tanlang: "
                "mavjud baza ustiga yozilmaydi."
            )

    run_tool("pg_restore", *connection_arguments(), "--no-owner",
             "--exit-on-error", "-d", new_database, file)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(f"Nusxa tayyor: {create_backup()}")
    elif len(sys.argv) == 4 and sys.argv[1] == "restore":
        restore_backup(sys.argv[2], sys.argv[3])
        print(f"Nusxa {sys.argv[3]} bazasiga tiklandi.")
    else:
        raise SystemExit(__doc__)
