"""
Loglar: logs/ papkasidagi fayllar va ekran.

Fayl 5 MB ga yetganda yangisi ochiladi, eskilardan 5 tasi saqlanadi.
Bot tokenlari va bazaning "DETAIL" qatorlari (ichida bemor ma'lumoti
bo'lishi mumkin) logga yozilishidan oldin yashiriladi.
"""
import logging
import os
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path(os.getenv("LOG_DIR") or Path(__file__).resolve().parent / "logs")

SECRETS = (
    (re.compile(r"\d{6,}:[A-Za-z0-9_-]{30,}"), "[token]"),
    (re.compile(r"DETAIL:.*"), "DETAIL: [yashirildi]"),
)


class SafeFormatter(logging.Formatter):
    def format(self, record):
        text = super().format(record)

        for pattern, replacement in SECRETS:
            text = pattern.sub(replacement, text)

        return text


def make_file_handler(name):
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    return RotatingFileHandler(
        LOG_DIR / f"{name}.log",
        maxBytes=5_000_000, backupCount=5, encoding="utf-8",
    )


def setup_logging(name):
    """name: "panel" yoki "bot" - log faylining nomi."""
    formatter = SafeFormatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    root = logging.getLogger()
    root.setLevel(logging.INFO)

    for old in root.handlers[:]:
        root.removeHandler(old)

    for handler in (logging.StreamHandler(), make_file_handler(name)):
        handler.setFormatter(formatter)
        root.addHandler(handler)


def setup_audit_log():
    """Admin harakatlari jurnali alohida faylda: logs/audit.log"""
    audit = logging.getLogger("audit")

    if not audit.handlers:
        handler = make_file_handler("audit")
        handler.setFormatter(SafeFormatter("%(asctime)s %(message)s"))
        audit.addHandler(handler)
