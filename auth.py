
from passlib.context import CryptContext
from database import fetch_one
from starlette.requests import Request
from fastapi import HTTPException, status


pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


def hash_password(password):
    return pwd_context.hash(password)


def verify_password(password, password_hash):
    return pwd_context.verify(password, password_hash)


# =========================
# ADMIN MA'LUMOTLARINI OLISH
# =========================

def get_admin_by_username(username):
    query = """
        SELECT id, clinic_id, full_name, username,
               password_hash, role, is_active
        FROM admin_users
        WHERE username = %s
    """
    return fetch_one(query, (username,))


def get_admin_by_id(admin_id):
    query = """
        SELECT id, clinic_id, full_name, username,
               password_hash, role, is_active
        FROM admin_users
        WHERE id = %s
    """
    return fetch_one(query, (admin_id,))


# =========================
# LOGIN TEKSHIRISH
# =========================

def authenticate_admin(username, password):
    admin = get_admin_by_username(username)

    if not admin or not admin[6]:
        # Javob vaqti bo'yicha login mavjudligini bilib bo'lmasligi uchun
        # bu holatda ham parol tekshirish vaqti sarflanadi.
        pwd_context.dummy_verify()
        return None

    if not verify_password(password, admin[4]):
        return None

    return admin


# =========================
# JORIY ADMINNI TEKSHIRISH
# =========================

def get_current_admin(request: Request):
    # Middleware tekshirgan bo'lsa, tayyor ma'lumotdan foydalanamiz
    admin = getattr(request.state, "admin", None)

    if admin is not None:
        return admin

    admin_id = request.session.get("admin_id")

    if not admin_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tizimga kirish talab qilinadi."
        )

    admin = get_admin_by_id(admin_id)

    if not admin or not admin[6]:
        request.session.clear()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrator faol emas yoki mavjud emas."
        )

    return admin


# =========================
# ADMIN RUXSATI
# =========================

def require_admin(request: Request):
    admin = get_current_admin(request)

    if admin[5] not in ("platform_admin", "clinic_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sizga bu bo'limga kirishga ruxsat yo'q."
        )

    return True


# =========================
# FAQAT PLATFORM ADMIN
# =========================

def require_platform_admin(request: Request):
    admin = get_current_admin(request)

    if admin[5] != "platform_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu bo'lim faqat platforma administratoriga ruxsat etilgan."
        )

    return True
