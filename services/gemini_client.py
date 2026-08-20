import requests
import ssl
import os
from dotenv import load_dotenv

def generate_dax(query):
    load_dotenv()
    GEMINI_AGENT_URL = os.getenv("GEMINI_AGENT_URL")
    print(GEMINI_AGENT_URL)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    # Disable SSL verification
    ssl._create_default_https_context = ssl._create_unverified_context

    payload = {
        "contents": [
            {
                "parts": [{"text": query}]
            }
        ]
    }

    headers = {
        "Content-Type": "application/json"
    }
    url = f"{GEMINI_AGENT_URL}key={GEMINI_API_KEY}"
    response = requests.post(url, json=payload, headers=headers)

    print("\n Status Code:", response.status_code)
    print(" Raw Response:\n", response.text)

    try:
        if (response.status_code==200):
            data = response.json()
            result = data["candidates"][0]["content"]["parts"][0]["text"]
            result = result.replace("```dax", "").replace("```", "").strip()
            print(result)
            return result
    except:
        return "ERROR"