import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if api_key:
    print("✅ Gemini API key topildi!")
    print("Kalit uzunligi:", len(api_key))
else:
    print("❌ Gemini API key topilmadi!")