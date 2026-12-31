import os
from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

# .env faylini topamiz
ENV_PATH = BASE_DIR / ".env"

# .env ichidagi ma'lumotlarni Python'ga yuklaymiz
load_dotenv(ENV_PATH)


# Bot tokenlari .env da emas, bazada shifrlangan holda saqlanadi
# (clinic_bot_settings jadvali), shuning uchun BOT_TOKEN talab qilinmaydi.

# Admin panel xavfsizlik kaliti
SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise ValueError("SECRET_KEY .env faylida topilmadi")

# Sayt https orqali ishlaganda .env da SESSION_HTTPS_ONLY=true qilinadi:
# shunda sessiya cookie'si faqat himoyalangan ulanishda yuboriladi.
SESSION_HTTPS_ONLY = (
    os.getenv("SESSION_HTTPS_ONLY", "false").strip().lower() == "true"
)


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