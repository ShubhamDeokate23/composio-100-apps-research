import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

gemini_key = os.getenv("GEMINI_API_KEY")
composio_key = os.getenv("COMPOSIO_API_KEY")

print("Gemini key loaded:", bool(gemini_key))
print("Composio key loaded:", bool(composio_key))

client = genai.Client(api_key=gemini_key)

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Say 'setup working' and nothing else."
)

print(response.text)