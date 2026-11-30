# # print("RESET SCRIPT ISHGA TUSHDI")
# # from getpass import getpass
# #
# # from auth import hash_password
# # from database import execute_query
# #
# #
# # username = "premium_admin"
# #
# # password = getpass("Yangi parolni kiriting: ")
# # confirm_password = getpass("Parolni qayta kiriting: ")
# #
# # if password != confirm_password:
# #     print("Parollar mos kelmadi!")
# # else:
# #     password_hash = hash_password(password)
# #
# #     result = execute_query(
# #         """
# #         UPDATE admin_users
# #         SET password_hash = %s
# #         WHERE username = %s
# #         """,
# #         (password_hash, username)
# #     )
# #
# #     if result == 1:
# #         print("Parol muvaffaqiyatli yangilandi!")
# #     else:
# #         print("Admin topilmadi!")
#
# print("1. SCRIPT ISHGA TUSHDI")
#
# from getpass import getpass
#
# print("2. GETPASS IMPORT BO'LDI")
#
# from auth import hash_password
#
# print("3. AUTH IMPORT BO'LDI")
#
# from database import execute_query
#
# print("4. DATABASE IMPORT BO'LDI")
#
# username = "premium_admin"
#
# password = getpass("Yangi parolni kiriting: ")
# confirm_password = getpass("Parolni qayta kiriting: ")
#
# if password != confirm_password:
#     print("Parollar mos kelmadi!")
# else:
#     password_hash = hash_password(password)
#
#     result = execute_query(
#         "UPDATE admin_users SET password_hash=%s WHERE username=%s",
#         (password_hash, username)
#     )
#
#     if result == 1:
#         print("Parol muvaffaqiyatli yangilandi!")
#     else:
#         print("Admin topilmadi yoki parol yangilanmadi!")

print("1. SCRIPT ISHGA TUSHDI")

from auth import hash_password
from database import execute_query

print("2. IMPORTLAR TUGADI")

username = input("Admin loginini kiriting: ")
print("Login:", username)


print("1. SCRIPT ISHGA TUSHDI")

from getpass import getpass

from auth import hash_password
from database import execute_query

print("2. IMPORTLAR TUGADI")

username = input("Admin loginini kiriting: ").strip()

password = getpass("Yangi parolni kiriting: ")
confirm_password = getpass("Parolni qayta kiriting: ")

if not username:
    print("Admin loginini kiriting!")
elif password != confirm_password:
    print("Parollar mos kelmadi!")
elif len(password) < 8:
    print("Parol kamida 8 ta belgidan iborat bo'lishi kerak!")
else:
    password_hash = hash_password(password)

    result = execute_query(
        "UPDATE admin_users SET password_hash=%s WHERE username=%s",
        (password_hash, username)
    )

    if result:
        print("Parol muvaffaqiyatli yangilandi!")
    else:
        print("Admin topilmadi!")


confirm_password = input("Parolni qayta kiriting: ")

if password != confirm_password:
    print("Parollar mos kelmadi!")
else:
    password_hash = hash_password(password)

    result = execute_query(
        "UPDATE admin_users SET password_hash=%s WHERE username=%s",
        (password_hash, username)
    )

    if result:
        print("Parol muvaffaqiyatli yangilandi!")
    else:
        print("Admin topilmadi!")