from app.database.mongodb import get_db
from app.memory.memory_ranker import rank_memories


async def retrieve_relevant_memories(user_id: str, query: str, top_k: int = 5) -> list[dict]:
    db = get_db()
    cursor = db.user_memories.find({"user_id": user_id, "active": True}).limit(100)
    candidates = []
    async for doc in cursor:
        doc["id"] = str(doc["_id"])
        candidates.append(doc)
    return rank_memories(query, candidates, top_k=top_k)
