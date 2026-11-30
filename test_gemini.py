import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=api_key)

response = client.models.generate_content(
    model="gemini-3.5-flash",
    contents="Salom! O'zbek tilida qisqa javob ber."
)

print("🤖 Gemini javobi:")
print(response.text)