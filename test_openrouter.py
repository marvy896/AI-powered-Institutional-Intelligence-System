
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load credentials from the .env file
load_dotenv()

# Retrieve API key and model
api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
model = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")

if not api_key:
    print("ERROR: OpenRouter API key was not found.")
    print("Check your .env file.")
    raise SystemExit(1)

try:
    # Connect to OpenRouter
    client = OpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1"
    )

    print("Connecting to OpenRouter...")

    # Send a simple test request
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": "Introduce yourself as the AI assistant of IMT Enugu in one sentence."
            }
        ],
        max_tokens=100
    )

    print("\nSUCCESS! OpenRouter is responding.")
    print("Model:", model)
    print("AI Response:")
    print(response.choices[0].message.content)

except Exception as e:
    print("\nCONNECTION FAILED")
    print("Error:", str(e))
