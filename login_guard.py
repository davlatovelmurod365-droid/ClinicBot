"""Parolni ketma-ket taxmin qilishdan himoya (login rate limiting)."""
import time
from threading import Lock

MAX_FAILURES = 5            # bitta login uchun
MAX_FAILURES_PER_IP = 30    # bitta manzildan barcha loginlar uchun
WINDOW_SECONDS = 15 * 60

# Xotirada saqlanadi: server qayta ishga tushsa tozalanadi va bir nechta
# server jarayoni bo'lsa, har biri alohida hisoblaydi.
_failures = {}
_lock = Lock()


def _keys(ip, username):
    return (
        (("user", ip, username.strip().lower()), MAX_FAILURES),
        (("ip", ip), MAX_FAILURES_PER_IP),
    )


def is_blocked(ip, username):
    now = time.monotonic()
    with _lock:
        for key in [k for k, times in _failures.items()
                    if now - times[-1] > WINDOW_SECONDS]:
            del _failures[key]
        return any(
            sum(now - t <= WINDOW_SECONDS for t in _failures.get(key, ())) >= limit
            for key, limit in _keys(ip, username)
        )


def add_failure(ip, username):
    with _lock:
        for key, limit in _keys(ip, username):
            _failures[key] = (_failures.get(key, []) + [time.monotonic()])[-limit:]


def reset(ip, username):
    with _lock:
        _failures.pop(("user", ip, username.strip().lower()), None)
