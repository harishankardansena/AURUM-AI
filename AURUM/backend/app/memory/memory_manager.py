from app.memory.memory_extractor import extract_memories
from app.memory.memory_retriever import retrieve_relevant_memories
from app.memory.memory_updater import upsert_memory


async def process_and_retrieve(user_id: str, user_message: str, top_k: int = 5) -> list[dict]:
    """Extract & upsert new memories from message, then retrieve relevant memories."""
    for mem in extract_memories(user_message):
        await upsert_memory(user_id, mem)
    return await retrieve_relevant_memories(user_id, user_message, top_k=top_k)
