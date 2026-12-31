"""Telegram xabarlari uchun yordamchi funksiyalar."""

# Telegram bitta xabarda 4096 belgidan ortig'ini qabul qilmaydi.
MESSAGE_LIMIT = 4000


def split_message(text, limit=MESSAGE_LIMIT):
    """Uzun matnni imkon qadar qator oxiridan bo'lib, ro'yxat qaytaradi."""
    parts = []

    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)

        if cut <= 0:
            cut = limit

        parts.append(text[:cut])
        text = text[cut:].lstrip("\n")

    if text.strip():
        parts.append(text)

    return parts
