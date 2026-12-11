from datetime import datetime, timezone
import re
from app.database.mongodb import get_db


def _word_overlap(a: str, b: str) -> float:
    wa = set(re.findall(r"[a-z0-9]+", a.lower()))
    wb = set(re.findall(r"[a-z0-9]+", b.lower()))
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / max(len(wa | wb), 1)


async def upsert_memory(user_id: str, mem: dict) -> str:
    """Update existing similar memory instead of creating duplicates."""
    db = get_db()
    now = datetime.now(timezone.utc)
    cursor = db.user_memories.find({
        "user_id": user_id,
        "category": mem.get("category", "important_facts"),
        "active": True,
    }).limit(30)

    async for existing in cursor:
        if _word_overlap(existing.get("content", ""), mem["content"]) >= 0.7:
            await db.user_memories.update_one(
                {"_id": existing["_id"]},
                {"$set": {
                    "content": mem["content"],
                    "importance": max(existing.get("importance", 5), mem.get("importance", 5)),
                    "confidence": mem.get("confidence", 1.0),
                    "updated_at": now,
                }},
            )
            return str(existing["_id"])

    doc = {
        "user_id": user_id,
        "memory_type": mem.get("memory_type", "fact"),
        "category": mem.get("category", "important_facts"),
        "content": mem["content"],
        "importance": mem.get("importance", 7),
        "confidence": mem.get("confidence", 1.0),
        "tags": mem.get("tags", []),
        "created_at": now,
        "updated_at": now,
        "active": True,
    }
    res = await db.user_memories.insert_one(doc)
    return str(res.inserted_id)
