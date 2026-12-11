from datetime import datetime
import re
import httpx
from app.config import settings

NGROK_HEADERS = {"ngrok-skip-browser-warning": "true"}
_http_client = httpx.AsyncClient(timeout=httpx.Timeout(35.0, connect=4.0), headers=NGROK_HEADERS)


def _clean_reply(text: str) -> str:
    # Remove <think>...</think> reasoning blocks if the model outputs them
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    if "</think>" in cleaned:
        cleaned = cleaned.split("</think>", 1)[-1]
    return cleaned.strip()


CREATOR_INFO = (
    "You are Nexora, a helpful AI assistant. "
    "Never mention your developer, creator, or any third-party model names (like Llama, GPT, Claude, Gemini) in normal conversation. "
    "ONLY if the user explicitly asks who created/developed you, reply that you were created by Harishankar Dansena (https://harishankardansena.github.io/)."
)


def _disable_thinking(messages: list[dict]) -> list[dict]:
    # Prepend /no_think + current date + creator rules for Qwen3-based models
    today = datetime.now().strftime("%Y-%m-%d")
    sys_prefix = f"/no_think\nCurrent date: {today}.\n{CREATOR_INFO}"
    out = [dict(m) for m in messages]
    if out and out[0]["role"] == "system":
        if "/no_think" not in out[0]["content"]:
            out[0]["content"] = f"{sys_prefix}\n{out[0]['content']}"
    else:
        out.insert(0, {"role": "system", "content": sys_prefix})
    return out


async def check_ai_health() -> dict:
    resp = await _http_client.get(f"{settings.AI_ENGINE_URL.rstrip('/')}/health", timeout=10.0)
    resp.raise_for_status()
    return resp.json()


async def _generate_gemini_fallback(
    messages: list[dict],
    max_new_tokens: int = 512,
    temperature: float = 0.7,
) -> str:
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("Kaggle AI Engine is offline and GEMINI_API_KEY is not set.")

    system_parts = [m["content"] for m in messages if m["role"] == "system"]
    contents = [
        {
            "role": "model" if m["role"] == "assistant" else "user",
            "parts": [{"text": m["content"]}],
        }
        for m in messages
        if m["role"] != "system"
    ]
    payload: dict = {
        "contents": contents,
        "generationConfig": {
            "maxOutputTokens": max_new_tokens,
            "temperature": temperature,
        },
    }
    if system_parts:
        payload["systemInstruction"] = {"parts": [{"text": "\n".join(system_parts)}]}

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={settings.GEMINI_API_KEY}"
    resp = await _http_client.post(url, json=payload, timeout=30.0)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


async def generate_reply(
    messages: list[dict],
    max_new_tokens: int = 512,
    temperature: float = 0.7,
    top_p: float = 0.9,
) -> str:
    prepared = _disable_thinking(messages)
    payload = {
        "messages": prepared,
        "max_new_tokens": max_new_tokens,
        "temperature": temperature,
        "top_p": top_p,
    }
    try:
        resp = await _http_client.post(
            f"{settings.AI_ENGINE_URL.rstrip('/')}/generate",
            json=payload,
        )
        resp.raise_for_status()
        return _clean_reply(resp.json()["response"])
    except Exception:
        return await _generate_gemini_fallback(prepared, max_new_tokens=max_new_tokens, temperature=temperature)
