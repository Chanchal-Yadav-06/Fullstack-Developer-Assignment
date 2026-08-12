import os
import requests
from dotenv import load_dotenv

load_dotenv()

AI_PROVIDER = os.getenv("AI_PROVIDER", "openai").lower()

SYSTEM_PROMPT = (
    "You are a friendly, concise customer support assistant. "
    "Answer clearly, stay on topic, and if you don't know something, "
    "say so honestly instead of guessing."
)


class AIServiceError(Exception):
    """Raised when the AI provider fails or is misconfigured."""
    pass


def get_ai_reply(user_message: str, history: list[dict]) -> str:
    """
    Get a reply from the configured AI provider.
    history: list of {"sender": "user"|"ai", "content": str} in chronological order.
    """
    if AI_PROVIDER == "openai":
        return _call_openai(user_message, history)
    elif AI_PROVIDER == "gemini":
        return _call_gemini(user_message, history)
    else:
        raise AIServiceError(f"Unknown AI_PROVIDER '{AI_PROVIDER}'. Use 'openai' or 'gemini'.")


def _call_openai(user_message: str, history: list[dict]) -> str:
    from openai import OpenAI

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise AIServiceError("OPENAI_API_KEY is not set in the environment.")

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    client = OpenAI(api_key=api_key)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in history:
        role = "assistant" if m["sender"] == "ai" else "user"
        messages.append({"role": role, "content": m["content"]})
    messages.append({"role": "user", "content": user_message})

    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=500,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        raise AIServiceError(f"OpenAI request failed: {e}")


def _call_gemini(user_message: str, history: list[dict]) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise AIServiceError("GEMINI_API_KEY is not set in the environment.")

    model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    contents = []
    for m in history:
        role = "model" if m["sender"] == "ai" else "user"
        contents.append({"role": role, "parts": [{"text": m["content"]}]})
    contents.append({"role": "user", "parts": [{"text": user_message}]})

    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 500},
    }

    try:
        resp = requests.post(url, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as e:
        raise AIServiceError(f"Gemini request failed: {e}")
