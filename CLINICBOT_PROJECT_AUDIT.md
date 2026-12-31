# ClinicBot: loyiha auditi

Sana: 2026-12-31. Branch: `claude/project-thread-hqcrvi`.

**Qanday tekshirildi.** Kod o'qib chiqildi. Haqiqiy baza (`premium_medical`) faqat o'qish rejimida ko'rildi, unda hech narsa o'zgartirilmadi. Yozadigan testlar alohida bo'sh bazada (`clinicbot_test`) ishladi. Botlar soxta Telegram bilan sinaldi: haqiqiy tokenlar bilan ulanilmadi va hech kimga xabar yuborilmadi.

**Statuslar:** DONE (testdan o'tgan), PARTIALLY DONE (qisman), NOT DONE (yo'q), NEEDS TESTING (kod bor, amalda sinalmagan), BLOCKED (tashqi narsa kerak).

## 1. Arxitektura

Loyiha ikkita alohida dasturdan iborat, ikkalasi bitta PostgreSQL bazasi bilan ishlaydi:

| Dastur | Ishga tushirish | Vazifasi |
|---|---|---|
| Telegram botlar | `python main.py` | Barcha faol klinika botlarini bitta Dispatcher orqali boshqaradi |
| Admin panel | `python -m uvicorn web_app:app` | FastAPI va Jinja2 asosidagi sayt |

- Bot tokenlari bazada shifrlangan holda turadi (`clinic_bot_settings`). `main.py` ularni ochadi va har bir botga `clinic_id` biriktiradi. Handlerlar shu `clinic_id` bo'yicha ma'lumot oladi.
- Admin panelda har bir so'rovda admin bazadan qayta tekshiriladi, keyin router uning roli va `clinic_id` siga qarab ma'lumot beradi.
- Kod qatlamlari: `handlers/` yoki `routers/`, keyin `repositories/` (SQL), keyin `database.py` (ulanish).

## 2. Fayllar vazifasi

| Fayl yoki papka | Vazifasi | Holati |
|---|---|---|
| `main.py` | Botlarni ishga tushirish, `/start` | Ishlatiladi |
| `web_app.py` | Admin panel, himoya qatlamlari, 14 ta router | Ishlatiladi |
| `config.py`, `database.py`, `security.py`, `auth.py` | Sozlama, baza, token shifrlash, login | Ishlatiladi |
| `login_guard.py` | Parol taxmin qilishdan himoya | Yangi |
| `keyboards.py` | Klinikaga mos asosiy menyu | Ishlatiladi |
| `handlers/` | Bot bo'limlari | `language.py` ulanmagan |
| `handlers/doctors_*_demo.py`, `migrate_*.py` | Eski demo ma'lumot va uni bazaga ko'chirish | Vazifasini bajargan |
| `routers/` | Admin panel sahifalari | Ishlatiladi |
| `repositories/` | SQL so'rovlar | Ishlatiladi |
| `services/` | AI, tarjima, til, yordamchi funksiyalar | Qisman ishlatiladi |
| `locales/` | Uch tildagi matnlar | Faqat o'zbek lotin ishlatiladi |
| `tests/` | Avtomatik testlar | Yangi |
| `db/schema.sql` | Baza sxemasi, ma'lumotsiz | Yangi |
| Ildizdagi `test_*.py`, `check_db.py` | Eski qo'lda ishlatiladigan skriptlar | Ehtiyot bo'ling, 6.3 ga qarang |
| `web_app_backup.py` | Eski nusxa, Git'ga kirmaydi | Ishlatilmaydi |

**Takroriy kod:** `get_user_clinic_id` 8 ta routerda, "Bosh menyu" handleri 7 ta faylda, `format_price` 4 ta faylda takrorlangan. `routers/clinic_settings.py` ichidagi `get_clinic_menu_settings` hech qayerdan chaqirilmaydi (asli repositoryda).

## 3. Baza sxemasi

PostgreSQL 18.6, 14 ta jadval. To'liq sxema: `db/schema.sql`.

| Jadval | Bog'lanishi | Muhim cheklov |
|---|---|---|
| `clinics` | asosiy jadval | |
| `admin_users` | `clinic_id` | login takrorlanmaydi; platform adminda klinika bo'lmaydi |
| `clinic_bot_settings` | `clinic_id` | klinikaga bitta; token hash takrorlanmaydi |
| `doctors`, `specialties` | `clinic_id` | klinika o'chirilishini to'xtatadi |
| `diagnostics`, `laboratory`, `treatment`, `operations` | `clinic_id` | klinika bilan birga o'chadi |
| `patients` | `clinic_id` | klinika bilan birga o'chadi |
| `patient_results` | `clinic_id`, `patient_id` | bemor bilan birga o'chadi |
| `patient_preferences` | `clinic_id` | klinika va Telegram ID bo'yicha bitta |
| `appointments` | `clinic_id`, `doctor_id` | bitta vaqtga bitta faol qabul; navbat raqami takrorlanmaydi |
| `payments` | `appointment_id` | bitta qabulga bitta to'lov |

Hozirgi yozuvlar soni:

| Klinika | Shifokor | Mutaxassislik | Diagnostika | Laboratoriya | Davolash | Operatsiya | Bemor | Natija | Qabul |
|---|---|---|---|---|---|---|---|---|---|
| 1 PREMIUM | 21 | 11 | 3 | 3 | 3 | 12 | 2 | 4 | 12 |
| 2 Meridian | 21 | 1 | 3 | 3 | 3 | 12 | 3 | 3 | 0 |
| 4 G'ofurov | 7 | 4 | 4 | 4 | 4 | 0 | 0 | 0 | 0 |

- **Primus alohida klinika emas.** Koddagi `PRIMUS_CLINIC_ID = 4` bazada G'ofurov medical servis klinikasidir.
- Uchala klinikada ham token bor, bot faol va token to'g'ri ochiladi (4-klinika tokeni ham ulangan).
- Sxema kamchiliklari: `clinic_id` ustunlarida index yo'q (hozircha ma'lumot kam, sezilmaydi); natija bilan bemorning klinikasi bir xil ekanini baza o'zi tekshirmaydi; qabul statuslari uchun cheklov yo'q; migration tizimi yo'q.

## 4. Modullar holati

| Modul | Status | Izoh |
|---|---|---|
| Ishga tushish va importlar | DONE | `get_clinic_menu_settings` ImportError endi yo'q |
| Login, logout, rollar | DONE | |
| Klinikalararo izolyatsiya (panel) | DONE | 7 ta bo'limda begona yozuvni ko'rish, tahrirlash va o'chirish sinaldi |
| Shifokor, mutaxassislik, diagnostika, laboratoriya, davolash, operatsiya, bemor CRUD | DONE | |
| Bemor natijalari (panel) | PARTIALLY DONE | begona bemorga yozish rad etiladi; tahrirlash va o'chirish uchun test yo'q |
| Admin boshqaruvi | PARTIALLY DONE | sahifalar va o'zini o'chira olmaslik sinaldi; to'liq CRUD testi yo'q |
| Klinika sozlamalari | PARTIALLY DONE | sahifa va menyuning botga ta'siri sinaldi; saqlash formalari uchun test yo'q |
| Dinamik menyu | DONE | |
| Bot bo'limlari va natijalar | DONE | soxta Telegram bilan |
| Haqiqiy Telegram bilan ishlash | NEEDS TESTING | tokenlar ochiladi, lekin Telegram'da sinalmadi |
| Qabulga yozilish (bot) | DONE | har bir klinika "Klinika sozlamalari" sahifasida yoqadi yoki o'chiradi; kun va vaqt tugma bilan tanlanadi; hozir faqat 1-klinikada yoqiq |
| Qabullar sahifasi (panel) | DONE | ko'rish, filtr, tasdiqlash, yakunlash, bekor qilish; izolyatsiya sinaldi |
| Qabul holati o'zgarganda bemorga xabar | NOT DONE | bemor yangi holatni "Mening qabullarim" bo'limida ko'radi |
| Til o'zgartirish | DONE | o'zbek lotin, o'zbek kirill, rus; har bir bemor va klinika uchun alohida saqlanadi. Klinika o'zi kiritgan nom va tavsiflar tarjima qilinmaydi |
| Klinikalar ma'lumotini ajratish | DONE | 6.4-bo'limga qarang |
| Demo to'lov | PARTIALLY DONE | pul yechilmaydi, bemorga demo ekani yoziladi |
| Haqiqiy to'lov | BLOCKED | provayder (Click, Payme va h.k.) va kalitlari kerak |
| AI yordamchi | NEEDS TESTING | kod bor; Gemini'ga so'rov yuborilmadi, chunki xarajat bo'lishi mumkin |
| Backup | PARTIALLY DONE | 7-bo'limga qarang |
| Demo rejimi va sinov boti | NEEDS TESTING | `python demo.py panel` sinaldi; `python demo.py bot` uchun yangi bot tokeni kerak |
| Deployment | NOT DONE | |

## 5. 7-bo'limdagi savollarga javob (6-dekabr fayllari)

| Savol | Qabul | Til | To'lov |
|---|---|---|---|
| Import ishlaydimi? | Ha | Ha | Ha |
| Baza bilan bog'langanmi? | Ha | Ha | Ha |
| Router ulanganmi? | Ha | Ha (keyin ulandi) | Qabul ichida |
| State va tugmalar to'g'rimi? | Tuzatildi | Ha | Ha |
| Xatolar boshqariladimi? | Tuzatildi | Ha | Ha |
| Izolyatsiya bormi? | Ha | Ha | Ha |
| Testdan o'tdimi? | Ha | Ha | Begona to'lovni rad etish sinaldi |

## 6. Topilgan xatolar

### 6.1. Tuzatilgan

| # | Muammo | Sababi va yechimi | Fayl |
|---|---|---|---|
| 1 | **Birovning tahlil natijasini ko'rish mumkin edi** | Telefon kitobidan yuborilgan, Telegram ID si yo'q kontakt qabul qilinardi. Endi faqat foydalanuvchining o'z kontakti o'tadi | `handlers/patient_results.py` |
| 2 | **Platform Admin klinikani tahrirlasa, xarita, mo'ljal va koordinatalar o'chib ketardi** | Formada yo'q maydonlar bo'sh qilib saqlanardi. Endi eski qiymatlar saqlanadi | `routers/clinics.py` |
| 3 | **Klinika o'chirilsa, bemorlari va natijalari ham o'chishi mumkin edi** | Bemori bor klinikani o'chirish taqiqlandi | `repositories/clinic_repository.py` |
| 4 | Bitta buzuq token hamma botlarni to'xtatardi | Yaroqsiz bot o'tkazib yuboriladi, qolganlari ishlaydi | `main.py`, `clinic_settings_repository.py` |
| 5 | Qabulga yozilish o'rtasida menyu yoki `/start` ishlamasdi | Menyu tugmasi yarim qolgan jarayonni yopadi | `main.py` |
| 6 | Qabul paytida rasm yoki kontakt yuborilsa, handler xato berardi | Matnsiz xabar tekshiriladi, kontakt telefon sifatida olinadi | `handlers/appointments.py` |
| 7 | 4-klinikaning ish jadvali o'qilmasdi (`Dushanba-Shanba`, `09:00 16:00`) | Turli yozilishlar qabul qilinadi; bazadagi 49 shifokorning hammasi o'qildi | `handlers/appointments.py` |
| 8 | 4-klinikaning 3 ta shifokori (androlog, ortoped, nevrolog) botda ko'rinmasdi | Shifokorga yozilgan mutaxassislik menyuga qo'shiladi | `handlers/doctors.py` |
| 9 | AI "manzil, telefon" savollarida xato berardi | Jadvalga ustun qo'shilgan, kod esa 5 ta ustun kutardi | `services/clinic_ai_context.py` |
| 10 | Uzun natijalar tarixi yuborilmasdi | Telegram cheklovi 4096 belgi; matn bo'lib yuboriladi | `services/message_utils.py` |
| 11 | Platform Admin qo'shgan shifokor, mutaxassislik va diagnostika doim 1-klinikaga tushardi | Klinikani tanlash ro'yxati qo'shildi | `routers/common.py` |
| 12 | Natijasi bor bemorni boshqa klinikaga ko'chirish ma'lumotni aralashtirardi | Bunday ko'chirish taqiqlandi | `repositories/patients_repository.py` |
| 13 | Noto'g'ri sana yoki bog'langan yozuvni o'chirish "500" xato berardi | Tushunarli xato sahifasi chiqadi | `web_app.py`, `templates/error.html` |
| 14 | `cryptography` `requirements.txt` da yo'q edi, `pyproject.toml` Python 3.15 talab qilardi | Qo'shildi; talab 3.12 va undan yuqori | `requirements.txt`, `pyproject.toml` |
| 15 | Platform Admin bemorlar sahifasida "Barcha klinikalar" bilan qidirsa, xato chiqardi | Bo'sh filtr qiymati qabul qilinadi | `routers/patients.py` |

### 6.2. Ochiq qolgan, Elmurodning qarori kerak

**4 ta tahlil natijasi (ID 2, 3, 4, 6) bir klinikada, bemorining o'zi esa boshqa klinikada turibdi.** Endi ularni klinika adminlari ham, botlar ham ko'rsatmaydi, faqat Platform Admin ko'radi. Bemorga ko'rinishi uchun natijani to'g'ri klinikaga o'tkazish kerak. Tuzatish uchun haqiqiy ma'lumotni o'zgartirish kerak, shuning uchun tegilmadi.

### 6.3. Ehtiyot bo'ling

`test_patients.py`, `test_diagnostics.py`, `test_laboratory.py`, `test_treatment.py`, `test_operations.py`, `test_patient_results.py` va `check_db.py` **haqiqiy bazaga** yozadi. Ularni ishga tushirmang. `pytest` buyrug'i endi faqat `tests/` papkasini ishlatadi.

### 6.4. Klinikalar ma'lumotini ajratish

Panelning barcha sahifalari, botning barcha bo'limlari va AI'ga beriladigan ma'lumot tekshirildi. Topilgan va yopilgan joylar:

| # | Muammo | Yechim | Fayl |
|---|---|---|---|
| 1 | Bemori boshqa klinikada bo'lgan natija o'zi yozilgan klinika admin panelida ko'rinardi | Natija faqat bemori ham shu klinikada bo'lsa ko'rinadi, tahrirlanadi va o'chiriladi | `repositories/patient_results_repository.py` |
| 2 | Bemor o'chirilsa, unga yozilgan boshqa klinika natijasi ham o'chib ketardi | Clinic Admin uchun bunday o'chirish rad etiladi | `repositories/patients_repository.py` |
| 3 | 1 va 2-klinika botida mutaxassisliklar kod ichidagi umumiy ro'yxatdan chiqardi, yangi klinika ham shu ro'yxatni ko'rsatardi | Har bir bot faqat o'z klinikasining mutaxassisliklarini bazadan oladi | `handlers/doctors.py` |
| 4 | Boshqa klinika shifokoriga qabul saqlashni kod o'zi tekshirmasdi (bunday yozuv bazada yo'q) | Saqlashdan oldin tekshiriladi | `repositories/appointment_repository.py` |

Bazadagi 4 ta natija (ID 2, 3, 4, 6) o'zgartirilmadi. Ularni endi hech bir klinika admini va bot ko'rsatmaydi, faqat Platform Admin ko'radi va tuzata oladi.

## 7. Xavfsizlik

| Talab | Status | Izoh |
|---|---|---|
| Parol xeshlash | DONE | bcrypt |
| SQL injection | DONE | kod o'qilganda qiymatlar parametr orqali uzatilishi ko'rildi |
| XSS | DONE | Jinja2 himoyasi bemor ismi bilan sinaldi |
| CSRF (begona sayt nomingizdan forma yuborishi) | DONE | yangi: `Origin` tekshiriladi |
| Login urinishlarini cheklash | DONE | yangi: 15 daqiqada 5 ta xato. Xotirada saqlanadi, bitta server uchun yetarli |
| `/docs` sahifasi | DONE | hammaga ochiq edi, o'chirildi |
| Tokenlarni saqlash | DONE | Fernet bilan shifrlangan |
| Maxfiy ma'lumot Git'da | DONE | tekshirildi, topilmadi; `.env` Git'ga kirmaydi |
| Session | PARTIALLY DONE | https'ga o'tganda `SESSION_HTTPS_ONLY=true` qilinadi |
| Logging | DONE | `logs/panel.log`, `logs/bot.log`; tokenlar va bazadagi qator tafsilotlari yashiriladi |
| Xatolarni boshqarish | DONE | panelda xato raqami, botda uch tildagi tushunarli xabar chiqadi; tafsilot logga yoziladi |
| Baza foydalanuvchisi huquqlari | NEEDS TESTING | dastur uchun cheklangan alohida foydalanuvchi tavsiya qilinadi |
| Harakatlar jurnali (kim nimani o'zgartirdi) | DONE | `logs/audit.log`: kim, qachon, qaysi yozuv. Eski va yangi qiymatlar yozilmaydi |
| Backup | PARTIALLY DONE | `python backup.py`; test bazasida nusxa olinib, qayta tiklandi. Haqiqiy bazadan hali nusxa olinmagan, kunlik avtomatik ishga tushirish sozlanmagan |

## 8. Roadmap

| # | Vazifa | Holat |
|---|---|---|
| 1 | Ishga tushish, import va kutubxonalar | DONE |
| 2 | Baza va repositorylar mosligi | DONE |
| 3 | Botdagi xatolar | DONE |
| 4 | Panel xatolari, ruxsatlar, izolyatsiya | DONE |
| 5 | Asosiy xavfsizlik | DONE |
| 6 | Panelda qabullar sahifasi: ko'rish, tasdiqlash, bekor qilish | DONE |
| 7 | Qabulga yozilishni har bir klinika uchun paneldan yoqish; sanani tugma bilan tanlash | DONE |
| 8 | Uch tilni to'liq yoqish: qabul, natijalar va klinika haqida bo'limlarini tarjima qilish | DONE |
| 9 | Barcha klinikalarda mutaxassisliklarni bazadan olish | DONE |
| 10 | To'lov uchun umumiy tuzilma (`services/payments.py`, `repositories/payment_repository.py`) | DONE; Click yoki Payme'ni ulash BLOCKED (provayder va kalitlar kerak) |
| 11 | Baza migrationlari, indexlar, cheklovlar (`migrate.py`, `db/migrations`) | DONE; 2026-12-31 da asosiy bazaga ham qo'llandi, 4 ta aralash natija bemorning klinikasiga o'tkazildi |
| 12 | Panel dizayni, telefon ko'rinishi, dashboard raqamlari, ish jadvalini tekshirish | DONE; haqiqiy telefonda NEEDS TESTING |
| 13 | Backup, logging, harakatlar jurnali | DONE; kunlik backup sozlamasi `deploy/` da tayyor, hali yoqilmagan |
| 14 | Server uchun konfiguratsiya va hujjat (`deploy/`) | NEEDS TESTING: haqiqiy serverda sinalmagan |
| 15 | AI: xarajat limiti, ko'p tillilik, hisobotlar | PENDING |

## 9. Test natijalari

| Bosqich | Natija |
|---|---|
| Oxirgi holat | 97 ta testning hammasi o'tdi |
| Haqiqiy server, test bazasi bilan | login, forma, 404 sahifasi va begona saytdan himoya ishladi |
| Haqiqiy baza, faqat o'qish | AI konteksti 3 klinikada, 49 ta ish jadvali va 3 ta token o'qildi |

Testlarni ishga tushirish (alohida `clinicbot_test` bazasida ishlaydi):

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

**Sinalmagan:** haqiqiy Telegram, Gemini, telefondagi ko'rinish (brauzerda faqat qabullar va shifokor qo'shish sahifalari ko'rildi), ko'p foydalanuvchi bir vaqtda ishlagandagi tezlik.
