# import asyncio
# from services.ai_service import ask_ai
#
#
# async def main():
#     javob = await ask_ai(
#         "O'zbek tilida javob ber. Sen kimsan?"
#     )
#
#     print("🤖 AI javobi:")
#     print(javob)
#
#
# asyncio.run(main())

import asyncio
from services.ai_service import ask_ai


async def main():

    clinic_id = 1

    javob = await ask_ai(
        clinic_id,
        "Sen kimsan?"
    )

    print("🤖 Natija:")
    print(javob)


asyncio.run(main())