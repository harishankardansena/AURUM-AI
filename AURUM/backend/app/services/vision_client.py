import base64
import os
from pathlib import Path
from typing import Optional

import httpx
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_PATH)

GENERATED_DIR = Path(__file__).resolve().parents[2] / "generated_images"
GENERATED_DIR.mkdir(parents=True, exist_ok=True)


def _vision_url() -> str:
    return os.getenv("VISION_API_URL", "").rstrip("/")


def _headers() -> dict:
    return {
        "X-API-Key": os.getenv("VISION_API_KEY", "aurum-dev-key"),
        "ngrok-skip-browser-warning": "true",
    }


async def check_vision_health() -> dict:
    url = _vision_url()
    if not url:
        return {"status": "offline", "detail": "VISION_API_URL not configured"}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{url}/health", headers=_headers())
        resp.raise_for_status()
        return resp.json()


async def list_vision_models() -> dict:
    url = _vision_url()
    if not url:
        raise RuntimeError("VISION_API_URL not configured")
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"{url}/models", headers=_headers())
        resp.raise_for_status()
        return resp.json()


async def generate_image(
    prompt: str,
    model: str = "juggernaut_xl",
    negative_prompt: str = "",
    steps: int = 25,
    guidance_scale: float = 7.5,
    width: Optional[int] = None,
    height: Optional[int] = None,
    seed: Optional[int] = None,
) -> dict:
    url = _vision_url()
    if not url:
        raise RuntimeError("VISION_API_URL not configured")

    payload = {
        "model": model,
        "prompt": prompt,
        "negative_prompt": negative_prompt,
        "steps": steps,
        "guidance_scale": guidance_scale,
        "width": width,
        "height": height,
        "seed": seed,
    }

    async with httpx.AsyncClient(timeout=180.0) as client:
        resp = await client.post(
            f"{url}/generate",
            json=payload,
            headers=_headers(),
        )
        resp.raise_for_status()
        data = resp.json()

    generation_id = data["generation_id"]
    filename = f"{generation_id}.png"
    local_path = GENERATED_DIR / filename
    local_path.write_bytes(base64.b64decode(data["image_base64"]))

    return {
        "generation_id": generation_id,
        "image_url": f"/generated_images/{filename}",
        "local_path": str(local_path),
        "metadata": data.get("metadata", {}),
    }
