from getpass import getpass
from auth import authenticate_admin

username = input("Login: ").strip()
password = getpass("Parol: ")

admin = authenticate_admin(username, password)

if admin:
    print("LOGIN MUVAFFAQIYATLI!")
    print("Admin:", admin[2])
    print("Role:", admin[5])
else:
    print("Login yoki parol noto'g'ri!")