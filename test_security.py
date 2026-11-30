from security import encrypt_token, decrypt_token

# Sinov uchun soxta token
test_token = "123456789:TEST_TOKEN_FAKE"

# Shifrlash
encrypted = encrypt_token(test_token)

# Qayta ochish
decrypted = decrypt_token(encrypted)

print("Asl token:", test_token)
print("Shifrlangan token:", encrypted)
print("Qayta ochilgan token:", decrypted)

if test_token == decrypted:
    print("✅ SHIFRLASH TESTI MUVAFFAQIYATLI")
else:
    print("❌ SHIFRLASH TESTI XATO")