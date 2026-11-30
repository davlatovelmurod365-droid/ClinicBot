import asyncio
from services.ai_service import ask_ai


async def main():
    clinic_id = 1

    prompt = "Belim og'riyapti. Qaysi shifokorga murojaat qilsam bo'ladi?"

    answer = await ask_ai(clinic_id, prompt)

    print("=" * 50)
    print("BEMOR SAVOL:")
    print(prompt)
    print("=" * 50)
    print("AI JAVOBI:")
    print(answer)
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())