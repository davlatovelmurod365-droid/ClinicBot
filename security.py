import hashlib
from cryptography.fernet import Fernet
from config import ENCRYPTION_KEY

from urllib.request import urlopen
from urllib.error import URLError, HTTPError
import json


fernet = Fernet(ENCRYPTION_KEY.encode())


# =========================
# TOKENNI SHIFRLASH
# =========================

def encrypt_token(token):
    return fernet.encrypt(token.encode()).decode()


# =========================
# SHIFRLANGAN TOKENNI OCHISH
# =========================

def decrypt_token(encrypted_token):
    return fernet.decrypt(encrypted_token.encode()).decode()


# =========================
# TOKEN HASHINI HISOBLASH
# =========================

def hash_token(token):
    token = token.strip()
    return hashlib.sha256(token.encode()).hexdigest()


# =========================
# TELEGRAM BOT TOKENINI TEKSHIRISH
# =========================

def check_telegram_token(token):
    token = token.strip()

    url = f"https://api.telegram.org/bot{token}/getMe"

    try:
        with urlopen(url, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))

        if result.get("ok"):
            bot_data = result.get("result", {})

            return {
                "valid": True,
                "username": bot_data.get("username"),
                "name": bot_data.get("first_name")
            }

        return {
            "valid": False,
            "username": None,
            "name": None
        }

    except Exception:
        return {
            "valid": False,
            "username": None,
            "name": None
        }