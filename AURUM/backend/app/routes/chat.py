import asyncio
from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.database.mongodb import get_db
from app.knowledge.rag_service import search_knowledge
from app.memory.memory_service import add_memory, extract_memory_candidate, list_memories
from app.services.ai_client import generate_reply
from app.services.auth_service import get_current_user
from app.services.web_search import needs_web_search, search_web_sync

router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatMessageRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    location: str | None = None


@router.post("/send")
async def send_message(req: ChatMessageRequest, current_user: dict = Depends(get_current_user)):
    db = get_db()
    user_id = current_user["id"]
    user_settings = current_user.get("settings", {})
    now = datetime.now(timezone.utc)

    if req.conversation_id:
        conv = await db.conversations.find_one({"_id": ObjectId(req.conversation_id), "user_id": user_id})
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        history = conv.get("messages", [])
    else:
        conv_doc = {
            "user_id": user_id,
            "title": req.message[:40] + ("..." if len(req.message) > 40 else ""),
            "messages": [],
            "created_at": now,
            "updated_at": now,
        }
        res = await db.conversations.insert_one(conv_doc)
        req.conversation_id = str(res.inserted_id)
        history = []

    # Auto-capture memory if user shared a fact/preference
    candidate = extract_memory_candidate(req.message)
    if candidate:
        await add_memory(user_id, candidate, source="auto")

    # Retrieve user memories & relevant RAG knowledge
    memories = await list_memories(user_id, limit=5)
    rag_hits = await search_knowledge(user_id, req.message, top_k=3)

    system_prompt = user_settings.get("system_prompt", "You are Aurum, a helpful AI assistant.")
    loc_triggers = ("weather", "mausam", "near me", "nearby", "where am i", "my city", "my location", "local", "trending", "news")
    if req.location and any(t in req.message.lower() for t in loc_triggers):
        system_prompt += f"\nUser Location: {req.location}."
    if memories:
        mem_text = "\n".join(f"- {m['content']}" for m in memories)
        system_prompt += f"\n\nUser Memories:\n{mem_text}"
    if rag_hits:
        rag_text = "\n".join(f"[{h['filename']}] {h['text']}" for h in rag_hits)
        system_prompt += f"\n\nRelevant Knowledge:\n{rag_text}"

    if needs_web_search(req.message):
        search_q = f"{req.message} {req.location}" if (req.location and any(t in req.message.lower() for t in loc_triggers)) else req.message
        try:
            web_hits = await asyncio.wait_for(asyncio.to_thread(search_web_sync, search_q, 2), timeout=2.5)
        except asyncio.TimeoutError:
            web_hits = []
        if web_hits:
            web_text = "\n".join(f"- {w['title']}: {w['body']} (Source: {w['href']})" for w in web_hits)
            system_prompt += (
                "\n\nLive Web Search Results (use ONLY these facts for current info, "
                "format cleanly with lists/tables, and include the Source URLs):\n"
                f"{web_text}"
            )

    llm_messages = [{"role": "system", "content": system_prompt}]
    llm_messages.extend({"role": m["role"], "content": m["content"]} for m in history[-6:])
    llm_messages.append({"role": "user", "content": req.message})

    try:
        reply = await generate_reply(
            messages=llm_messages,
            max_new_tokens=user_settings.get("max_new_tokens", 512),
            temperature=user_settings.get("temperature", 0.7),
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI Engine error: {e}")

    new_entries = [
        {"role": "user", "content": req.message, "timestamp": now},
        {"role": "assistant", "content": reply, "timestamp": datetime.now(timezone.utc)},
    ]
    await db.conversations.update_one(
        {"_id": ObjectId(req.conversation_id)},
        {"$push": {"messages": {"$each": new_entries}}, "$set": {"updated_at": datetime.now(timezone.utc)}},
    )

    return {"conversation_id": req.conversation_id, "reply": reply}


@router.get("/conversations")
async def list_conversations(current_user: dict = Depends(get_current_user)):
    db = get_db()
    cursor = db.conversations.find({"user_id": current_user["id"]}, {"messages": 0}).sort("updated_at", -1)
    items = []
    async for doc in cursor:
        items.append({"id": str(doc["_id"]), "title": doc.get("title", "New Chat"), "updated_at": doc.get("updated_at")})
    return {"conversations": items}


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str, current_user: dict = Depends(get_current_user)):
    db = get_db()
    conv = await db.conversations.find_one({"_id": ObjectId(conversation_id), "user_id": current_user["id"]})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {
        "id": str(conv["_id"]),
        "title": conv.get("title", "New Chat"),
        "messages": conv.get("messages", []),
    }


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str, current_user: dict = Depends(get_current_user)):
    db = get_db()
    res = await db.conversations.delete_one({"_id": ObjectId(conversation_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True}
