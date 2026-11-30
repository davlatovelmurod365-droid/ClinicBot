import os
from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

# .env faylini topamiz
ENV_PATH = BASE_DIR / ".env"

# .env ichidagi ma'lumotlarni Python'ga yuklaymiz
load_dotenv(ENV_PATH)


BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN .env faylida topilmadi")

# Admin panel xavfsizlik kaliti
SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise ValueError("SECRET_KEY .env faylida topilmadi")


# PostgreSQL ma'lumotlari
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "premium_medical")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# Tokenlarni shifrlash kaliti
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")

if not ENCRYPTION_KEY:
    raise ValueError("ENCRYPTION_KEY .env faylida topilmadi")

try:
    from cryptography.fernet import Fernet
    Fernet(ENCRYPTION_KEY.encode())
except Exception as error:
    raise ValueError(
        "ENCRYPTION_KEY noto'g'ri formatda!"
    ) from error