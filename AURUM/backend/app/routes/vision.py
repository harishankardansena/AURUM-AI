from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.database.mongodb import get_db
from app.services.vision_client import (
    check_vision_health,
    generate_image,
    list_vision_models,
)

router = APIRouter(prefix="/vision", tags=["vision"])


class VisionGenerateRequest(BaseModel):
    prompt: str
    model: str = "juggernaut_xl"
    negative_prompt: str = ""
    steps: int = 25
    guidance_scale: float = 7.5
    width: Optional[int] = None
    height: Optional[int] = None
    seed: Optional[int] = None


@router.get("/health")
async def vision_health():
    try:
        return await check_vision_health()
    except Exception as exc:
        return {"status": "offline", "detail": str(exc)}


@router.get("/models")
async def vision_models():
    try:
        return await list_vision_models()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Vision worker error: {exc}")


@router.post("/generate")
async def vision_generate(req: VisionGenerateRequest):
    try:
        result = await generate_image(
            prompt=req.prompt,
            model=req.model,
            negative_prompt=req.negative_prompt,
            steps=req.steps,
            guidance_scale=req.guidance_scale,
            width=req.width,
            height=req.height,
            seed=req.seed,
        )
        db = get_db()
        await db.generations.insert_one({
            "generation_id": result["generation_id"],
            "prompt": req.prompt,
            "model": req.model,
            "image_url": result["image_url"],
            "metadata": result["metadata"],
            "created_at": datetime.now(timezone.utc),
        })
        return result
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Vision generation failed: {exc}")
