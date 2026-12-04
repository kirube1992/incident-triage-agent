import os
import httpx
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Missing GEMINI_API_KEY in .env file!")

url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent"
headers = {
    "Content-Type": "application/json",
    "X-goog-api-key": api_key,
}
payload = {
    "contents": [{"parts": [{"text": "Reply with exactly: Connection successful!"}]}]
}

response = httpx.post(url, headers=headers, json=payload, timeout=60.0)
response.raise_for_status()

reply = response.json()["candidates"][0]["content"]["parts"][0]["text"]
print("LLM Response:", reply.strip())

