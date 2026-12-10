from datetime import datetime, timezone
from bson import ObjectId
from app.database.mongodb import get_db


async def add_memory(user_id: str, content: str, source: str = "auto") -> str:
    db = get_db()
    doc = {
        "user_id": user_id,
        "content": content.strip(),
        "source": source,
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.memories.insert_one(doc)
    return str(res.inserted_id)


async def list_memories(user_id: str, limit: int = 20) -> list[dict]:
    db = get_db()
    cursor = db.memories.find({"user_id": user_id}).sort("created_at", -1).limit(limit)
    items = []
    async for doc in cursor:
        items.append({
            "id": str(doc["_id"]),
            "content": doc["content"],
            "source": doc.get("source", "auto"),
            "created_at": doc.get("created_at"),
        })
    return items


async def delete_memory(user_id: str, memory_id: str) -> bool:
    db = get_db()
    res = await db.memories.delete_one({"_id": ObjectId(memory_id), "user_id": user_id})
    return res.deleted_count > 0


def extract_memory_candidate(user_message: str) -> str | None:
    """Simple heuristic to auto-capture user preferences/facts."""
    lower = user_message.lower()
    triggers = ("my name is ", "i live in ", "i work as ", "i prefer ", "remember that ", "mera naam ")
    if any(t in lower for t in triggers) and len(user_message) < 300:
        return user_message.strip()
    return None
