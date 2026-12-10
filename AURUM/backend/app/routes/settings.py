from bson import ObjectId
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.database.mongodb import get_db
from app.services.ai_client import check_ai_health
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/settings", tags=["Settings"])


class UpdateSettingsRequest(BaseModel):
    system_prompt: str | None = None
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    max_new_tokens: int | None = Field(default=None, ge=32, le=4096)


@router.get("/")
async def get_settings(current_user: dict = Depends(get_current_user)):
    return {"settings": current_user.get("settings", {})}


@router.put("/")
async def update_settings(req: UpdateSettingsRequest, current_user: dict = Depends(get_current_user)):
    db = get_db()
    updates = {f"settings.{k}": v for k, v in req.model_dump(exclude_none=True).items()}
    if updates:
        await db.users.update_one({"_id": ObjectId(current_user["id"])}, {"$set": updates})
    user = await db.users.find_one({"_id": ObjectId(current_user["id"])})
    return {"settings": user.get("settings", {})}


@router.get("/ai-status")
async def ai_status():
    try:
        health = await check_ai_health()
        return {"online": True, "details": health}
    except Exception as e:
        return {"online": False, "error": str(e)}
