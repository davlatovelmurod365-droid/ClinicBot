
from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from keyboards import get_main_menu
router = Router()

# Mutaxassisliklar va ularning ma'lumotlari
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


# Shifokorlar menyusi
doctors_menu = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Oftalmolog"),
            KeyboardButton(text="LOR")
        ],
        [
            KeyboardButton(text="Terapevt"),
            KeyboardButton(text="Xirurg")
        ],
        [
            KeyboardButton(text="Kardiolog"),
            KeyboardButton(text="Travmatolog")
        ],
        [
            KeyboardButton(text="Pediatr"),
            KeyboardButton(text="Urolog")
        ],
        [
            KeyboardButton(text="Ginekolog"),
            KeyboardButton(text="Nevrolog")
        ],
        [
            KeyboardButton(text="⬅️ Bosh menyu")
        ]
    ],
    resize_keyboard=True,
    is_persistent=True,
    input_field_placeholder="Mutaxassislikni tanlang..."
)


# Shifokorlar bo'limini ochish
@router.message(F.text == "👨‍⚕️ Shifokorlar")
async def show_doctors(message: Message):
    await message.answer(
        "SHIFOKORLAR BO'LIMI\n\n"
        "Klinikamiz mutaxassisliklari bilan tanishing.\n"
        "Kerakli yo'nalishni tanlang:",
        reply_markup=doctors_menu
    )


# Tanlangan mutaxassislik haqida ma'lumot
@router.message(F.text.in_(specialties.keys()))
async def show_specialty_info(message: Message):
    specialty = specialties[message.text]

    text = (
        f"{message.text.upper()}\n\n"
        "Qaysi holatlarda murojaat qilish mumkin:\n"
    )

    for complaint in specialty["complaints"]:
        text += f"• {complaint}\n"

    text += "\nKLINIKA MUTAXASSISLARI\n\n"

    for index, doctor in enumerate(specialty["doctors"], start=1):
        text += (
            f"{index}. {doctor['name']}\n"
            f"Tajriba: {doctor['experience']}\n"
            f"Qabul kunlari: {doctor['days']}\n"
            f"Ish vaqti: {doctor['time']}\n"
            f"Qabul narxi: {doctor['price']}\n\n"
        )

    text += (
        "Eslatma: barcha ma'lumotlar demo loyiha uchun "
        "namunaviy hisoblanadi."
    )

    await message.answer(
        text,
        reply_markup=doctors_menu
    )


# Bosh menyuga qaytish
@router.message(F.text == "⬅️ Bosh menyu")
async def back_to_main(message: Message):

    clinic_id = getattr(message.bot, "clinic_id", None)

    clinic_menu = get_main_menu(clinic_id)

    await message.answer(
        "Asosiy menyuga qaytdingiz.\n"
        "Kerakli bo'limni tanlang:",
        reply_markup=clinic_menu
    )