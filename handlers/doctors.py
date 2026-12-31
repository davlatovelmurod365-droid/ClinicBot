from aiogram import Router
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

from keyboards import get_main_menu

from repositories.doctor_repository import (
    get_doctors_by_clinic,
    get_doctors_by_specialty,
)
from repositories.specialty_repository import get_specialties_by_clinic

from services.translation_service import (
    SPECIALTY_NAMES,
    get_text,
    get_text_filter,
    get_specialty_name,
    get_specialty_key,
    get_specialty_filter,
    get_user_language,
    format_money,
    translate_days,
)
from services.complaints import get_complaints

router = Router()


PRIMUS_CLINIC_ID = 4


def get_primus_specialties():
    """
    Faqat Primus klinikasining mutaxassisliklarini bazadan oladi.

    Shifokorga yozilgan, lekin mutaxassisliklar ro'yxatiga kiritilmagan
    yo'nalishlar ham qo'shiladi, aks holda shifokor botda ko'rinmay qoladi.
    """
    columns, rows = get_specialties_by_clinic(PRIMUS_CLINIC_ID)
    result = [dict(zip(columns, row)) for row in rows]
    names = {item["name"] for item in result}

    columns, rows = get_doctors_by_clinic(PRIMUS_CLINIC_ID)

    for row in rows:
        name = dict(zip(columns, row))["specialty"]

        if name not in names:
            names.add(name)
            result.append({"name": name})

    return result


def get_primus_doctors_menu(language):
    """Primus uchun menyu: faqat specialties jadvalidagi clinic_id=4."""
    specialty_rows = get_primus_specialties()
    names = [item["name"] for item in specialty_rows if item.get("name")]

    keyboard = []

    for index in range(0, len(names), 2):
        keyboard.append([
            KeyboardButton(text=get_specialty_name(name, language))
            for name in names[index:index + 2]
        ])

    keyboard.append([
        KeyboardButton(
            text=get_text(language, "back_main", "⬅️ Bosh menyu")
        )
    ])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder=get_text(
            language,
            "select_specialty_prompt",
            "Mutaxassislikni tanlang..."
        )
    )


async def is_primus_specialty(message: Message) -> bool:
    """Faqat Primus botida bazadagi mutaxassislik nomlarini taniydi."""
    if getattr(message.bot, "clinic_id", None) != PRIMUS_CLINIC_ID:
        return False

    return find_primus_specialty(message.text) is not None


def find_primus_specialty(text):
    """Istalgan tildagi tugma matnidan bazadagi mutaxassislik nomini topadi."""
    if not text:
        return None

    for item in get_primus_specialties():
        name = item.get("name")

        if name and text in (name, *SPECIALTY_NAMES.get(name, {}).values()):
            return name

    return None




# ==========================================================
# MUTAXASSISLIKLAR VA ULARNING MA'LUMOTLARI
# ==========================================================

specialties = {
    "Oftalmolog": {
        "complaints": [
            "Ko'rish xiralashishi",
            "Ko'z og'rig'i",
            "Ko'z qizarishi",
            "Ko'z yoshlanishi",
            "Ko'rish pasayishi"
        ],
        "doctors": [
            {
                "name": "Dilnoza Karimova",
                "experience": "12 yil",
                "price": "150 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "09:00 – 16:00"
            },
            {
                "name": "Anvar Jo'rayev",
                "experience": "8 yil",
                "price": "140 000 so'm",
                "days": "Dushanba – Juma",
                "time": "10:00 – 17:00"
            }
        ]
    },

    "LOR": {
        "complaints": [
            "Quloq og'rig'i",
            "Eshitish pasayishi",
            "Burun bitishi",
            "Tomoq og'rig'i",
            "Burun bo'shliqlari bilan bog'liq shikoyatlar"
        ],
        "doctors": [
            {
                "name": "Jasur Rahimov",
                "experience": "10 yil",
                "price": "140 000 so'm",
                "days": "Dushanba – Juma",
                "time": "09:00 – 17:00"
            },
            {
                "name": "Mohira Aliyeva",
                "experience": "7 yil",
                "price": "130 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "09:00 – 15:00"
            }
        ]
    },

    "Terapevt": {
        "complaints": [
            "Isitma",
            "Yo'tal",
            "Holsizlik",
            "Bosh og'rig'i",
            "Umumiy sog'liq muammolari"
        ],
        "doctors": [
            {
                "name": "Malika Sobirova",
                "experience": "15 yil",
                "price": "120 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "08:00 – 15:00"
            },
            {
                "name": "Shuhrat Karimov",
                "experience": "10 yil",
                "price": "120 000 so'm",
                "days": "Dushanba – Juma",
                "time": "09:00 – 17:00"
            },
            {
                "name": "Feruza Tursunova",
                "experience": "8 yil",
                "price": "110 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "09:00 – 16:00"
            }
        ]
    },

    "Xirurg": {
        "complaints": [
            "Jarohatlar",
            "Yiringli yaralar",
            "Qorin sohasidagi ayrim og'riqlar",
            "Jarrohlik ko'rigini talab qiladigan holatlar"
        ],
        "doctors": [
            {
                "name": "Azizbek Tursunov",
                "experience": "14 yil",
                "price": "180 000 so'm",
                "days": "Dushanba – Juma",
                "time": "10:00 – 17:00"
            },
            {
                "name": "Rustam Qodirov",
                "experience": "9 yil",
                "price": "160 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "09:00 – 15:00"
            }
        ]
    },

    "Kardiolog": {
        "complaints": [
            "Qon bosimi bilan bog'liq muammolar",
            "Yurak sohasidagi og'riqlar",
            "Yurak urishining tezlashishi",
            "Yurak ritmining buzilishi",
            "Hansirash va tez charchash"
        ],
        "doctors": [
            {
                "name": "Shahnoza Ismoilova",
                "experience": "11 yil",
                "price": "160 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "09:00 – 16:00"
            },
            {
                "name": "Diyorbek Xasanov",
                "experience": "8 yil",
                "price": "150 000 so'm",
                "days": "Dushanba – Juma",
                "time": "10:00 – 17:00"
            }
        ]
    },

    "Travmatolog": {
        "complaints": [
            "Suyak va bo'g'im og'riqlari",
            "Lat yeyish",
            "Pay cho'zilishi",
            "Sinishdan shubhalanish",
            "Harakatlanishdagi qiyinchiliklar"
        ],
        "doctors": [
            {
                "name": "Sardor Qodirov",
                "experience": "9 yil",
                "price": "150 000 so'm",
                "days": "Dushanba – Juma",
                "time": "09:00 – 17:00"
            },
            {
                "name": "Akmal Raximov",
                "experience": "7 yil",
                "price": "140 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "09:00 – 15:00"
            }
        ]
    },

    "Pediatr": {
        "complaints": [
            "Bolalarda isitma",
            "Yo'tal va shamollash",
            "Ovqat hazm qilish muammolari",
            "Bolaning rivojlanishi bo'yicha maslahat",
            "Bolalar salomatligi bilan bog'liq shikoyatlar"
        ],
        "doctors": [
            {
                "name": "Madina Abdullayeva",
                "experience": "13 yil",
                "price": "130 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "08:00 – 16:00"
            },
            {
                "name": "Sevara Islomova",
                "experience": "9 yil",
                "price": "120 000 so'm",
                "days": "Dushanba – Juma",
                "time": "09:00 – 17:00"
            },
            {
                "name": "Olimjon Ergashev",
                "experience": "7 yil",
                "price": "110 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "09:00 – 15:00"
            }
        ]
    },

    "Urolog": {
        "complaints": [
            "Siydik chiqarishda qiyinchilik",
            "Tez-tez siyish",
            "Buyrak sohasi og'rig'i",
            "Erkaklar salomatligi bilan bog'liq shikoyatlar"
        ],
        "doctors": [
            {
                "name": "Akmal Ergashev",
                "experience": "10 yil",
                "price": "150 000 so'm",
                "days": "Dushanba – Juma",
                "time": "10:00 – 17:00"
            }
        ]
    },

    "Ginekolog": {
        "complaints": [
            "Hayz sikli buzilishi",
            "Pastki qorin og'rig'i",
            "Homiladorlikni kuzatish",
            "Ayollar salomatligi bilan bog'liq shikoyatlar"
        ],
        "doctors": [
            {
                "name": "Nargiza Usmonova",
                "experience": "16 yil",
                "price": "170 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "09:00 – 16:00"
            },
            {
                "name": "Madina Sobirova",
                "experience": "9 yil",
                "price": "150 000 so'm",
                "days": "Dushanba – Juma",
                "time": "10:00 – 17:00"
            }
        ]
    },

    "Nevrolog": {
        "complaints": [
            "Bosh og'rig'i",
            "Bosh aylanishi",
            "Bel og'rig'i",
            "Qo'l-oyoqlarda uvishish",
            "Uyqu bilan bog'liq shikoyatlar"
        ],
        "doctors": [
            {
                "name": "Bekzod Aliyev",
                "experience": "12 yil",
                "price": "150 000 so'm",
                "days": "Dushanba – Juma",
                "time": "09:00 – 17:00"
            },
            {
                "name": "Gulbahor Karimova",
                "experience": "8 yil",
                "price": "140 000 so'm",
                "days": "Dushanba – Shanba",
                "time": "09:00 – 15:00"
            }
        ]
    }
}


# ==========================================================
# SHIFOKORLAR MENYUSI
# ==========================================================

def get_doctors_menu(language):
    keyboard = []

    specialty_keys = list(specialties.keys())

    for index in range(0, len(specialty_keys), 2):
        row = [
            KeyboardButton(
                text=get_specialty_name(key, language)
            )
            for key in specialty_keys[index:index + 2]
        ]

        keyboard.append(row)

    keyboard.append([
        KeyboardButton(
            text=get_text(
                language,
                "back_main",
                "⬅️ Bosh menyu"
            )
        )
    ])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder=get_text(
            language,
            "select_specialty_prompt",
            "Mutaxassislikni tanlang..."
        )
    )


# ==========================================================
# SHIFOKORLAR BO'LIMINI OCHISH
# ==========================================================

@router.message(get_text_filter("doctors"))
async def show_doctors(message: Message):
    language = get_user_language(message)
    clinic_id = getattr(message.bot, "clinic_id", None)

    doctors_title = get_text(
        language,
        "doctors_title",
        "SHIFOKORLAR BO'LIMI"
    )

    select_prompt = get_text(
        language,
        "select_specialty_prompt",
        "Kerakli yo'nalishni tanlang:"
    )

    # Faqat Primus: mutaxassisliklar PostgreSQL'dan olinadi.
    if clinic_id == PRIMUS_CLINIC_ID:
        primus_specialties = get_primus_specialties()

        if not primus_specialties:
            await message.answer(
                get_text(language, "no_doctors"),
                reply_markup=get_main_menu(clinic_id, language)
            )
            return

        reply_markup = get_primus_doctors_menu(language)

    else:
        # Compass va Meridian uchun avvalgi menyu saqlanadi.
        reply_markup = get_doctors_menu(language)


    await message.answer(
    f"{doctors_title}\n\n{select_prompt}",
         reply_markup=reply_markup
)

# ==========================================================
# TANLANGAN MUTAXASSISLIK HAQIDA MA'LUMOT
# ==========================================================

@router.message(is_primus_specialty)
async def show_primus_specialty_info(message: Message):
    language = get_user_language(message)
    clinic_id = getattr(message.bot, "clinic_id", None)
    not_specified = get_text(language, "not_specified")
    years = get_text(language, "years")

    # Qo'shimcha himoya: bu handler faqat Primus uchun.
    if clinic_id != PRIMUS_CLINIC_ID:
        return

    specialty_name = find_primus_specialty(message.text)

    columns, rows = get_doctors_by_specialty(
        specialty_name,
        clinic_id=PRIMUS_CLINIC_ID
    )
    doctors = [dict(zip(columns, row)) for row in rows]

    specialists_title = get_text(language, "clinic_specialists", "KLINIKA MUTAXASSISLARI")
    experience_label = get_text(language, "experience", "Tajriba")
    days_label = get_text(language, "working_days", "Qabul kunlari")
    time_label = get_text(language, "working_time", "Ish vaqti")
    price_label = get_text(language, "consultation_price", "Qabul narxi")

    # Primus shifokorlari diagnostika bo'limidagi kabi tartibli formatda.
    response = f"🩺 {get_specialty_name(specialty_name, language).upper()}\n\n"

    if not doctors:
        response += get_text(language, "no_doctors_in_specialty")
    else:
        response += f"👨‍⚕️ {specialists_title}\n\n"

        for index, doctor in enumerate(doctors, start=1):
            experience = doctor.get("experience")
            price = doctor.get("consultation_price")
            full_name = doctor.get("full_name") or not_specified
            experience_text = f"{experience} {years}" if experience is not None else not_specified
            price_text = format_money(price, language)
            working_days = translate_days(doctor.get("working_days") or not_specified, language)
            working_hours = doctor.get("working_hours") or not_specified

            response += (
                f"{index}. 👨‍⚕️ {full_name}\n\n"
                f"💼 {experience_label}: {experience_text}\n"
                f"📅 {days_label}: {working_days}\n"
                f"🕒 {time_label}: {working_hours}\n"
                f"💰 {price_label}: {price_text}\n"
            )
            if index < len(doctors):
                response += "\n━━━━━━━━━━━━━━\n\n"

    await message.answer(
        response,
        reply_markup=get_primus_doctors_menu(language)
    )


@router.message(get_specialty_filter())
async def show_specialty_info(message: Message):
    language = get_user_language(message)
    clinic_id = getattr(message.bot, "clinic_id", None)

    not_specified = get_text(language, "not_specified")
    years = get_text(language, "years")

    specialty_key = get_specialty_key(message.text)

    if specialty_key not in specialties:
        return

    specialty = specialties[specialty_key]

    # Compass demo (clinic_id=1): shifokorlar PostgreSQL bazasidan olinadi.
    # Barcha klinikalar shifokorlarini PostgreSQL bazasidan olamiz.
    if clinic_id is None:
        doctors = []
    else:
        columns, rows = get_doctors_by_specialty(
            specialty_key,
            clinic_id=clinic_id
        )

        database_doctors = [
            dict(zip(columns, row))
            for row in rows
        ]

        doctors = []

        for doctor in database_doctors:
            experience = doctor.get("experience")
            price = doctor.get("consultation_price")

            price_text = format_money(price, language)

            doctors.append({
                "name": doctor.get("full_name") or not_specified,
                "experience": (
                    f"{experience} {years}"
                    if experience is not None
                    else not_specified
                ),
                "days": translate_days(doctor.get("working_days") or not_specified, language),
                "time": doctor.get("working_hours") or not_specified,
                "price": price_text,
            })

    specialty_name = get_specialty_name(
        specialty_key,
        language
    )

    complaints_title = get_text(
        language,
        "complaints",
        "Qaysi holatlarda murojaat qilish mumkin:"
    )

    specialists_title = get_text(
        language,
        "clinic_specialists",
        "KLINIKA MUTAXASSISLARI"
    )

    experience_label = get_text(
        language,
        "experience",
        "Tajriba"
    )

    days_label = get_text(
        language,
        "working_days",
        "Qabul kunlari"
    )

    time_label = get_text(
        language,
        "working_time",
        "Ish vaqti"
    )

    price_label = get_text(
        language,
        "consultation_price",
        "Qabul narxi"
    )

    demo_note = get_text(
        language,
        "demo_note",
        "Eslatma: barcha ma'lumotlar demo loyiha uchun namunaviy hisoblanadi."
    )

    response = (
        f"{specialty_name.upper()}\n\n"
        f"{complaints_title}\n"
    )

    # Shikoyatlar
    for complaint in get_complaints(
        specialty_key, specialty["complaints"], language
    ):
        response += f"• {complaint}\n"

    response += f"\n{specialists_title}\n\n"

    # Shifokorlar
    if not doctors:
        response += get_text(language, "no_doctors_in_specialty") + "\n\n"
    else:
        for index, doctor in enumerate(doctors, start=1):
            response += (
                f"{index}. {doctor['name']}\n"
                f"{experience_label}: {doctor['experience']}\n"
                f"{days_label}: {doctor['days']}\n"
                f"{time_label}: {doctor['time']}\n"
                f"{price_label}: {doctor['price']}\n\n"
            )

    response += demo_note

    await message.answer(
        response,
        reply_markup=get_doctors_menu(language)
    )


# ==========================================================
# BOSH MENYUGA QAYTISH
# ==========================================================

@router.message(get_text_filter("back_main"))
async def back_to_main(message: Message):
    clinic_id = getattr(
        message.bot,
        "clinic_id",
        None
    )

    language = get_user_language(message)

    clinic_menu = get_main_menu(
        clinic_id,
        language
    )

    main_menu_text = get_text(
        language,
        "main_menu",
        "Asosiy menyuga qaytdingiz."
    )

    select_prompt = get_text(
        language,
        "select_section",
        "Kerakli bo'limni tanlang:"
    )

    await message.answer(
        f"{main_menu_text}\n{select_prompt}",
        reply_markup=clinic_menu
    )
