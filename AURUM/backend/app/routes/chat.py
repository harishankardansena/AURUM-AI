import asyncio
from datetime import datetime, timezone
from pathlib import Path
import sys
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

AI_ENGINE_DIR = Path(__file__).resolve().parents[3] / "ai-engine"
if str(AI_ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(AI_ENGINE_DIR))

from intelligence.task_router import detect_task, load_profile
from intelligence.prompt_manager import get_system_prompt

from app.database.mongodb import get_db
from app.knowledge.citation_manager import build_citations
from app.knowledge.knowledge_router import route_knowledge
from app.knowledge.rag_service import list_documents, search_knowledge
from app.memory.memory_manager import process_and_retrieve
from app.reliability.reliability_engine import verify_response
from app.services.ai_client import generate_reply
from app.services.auth_service import get_current_user
from app.tools.tool_executor import execute_tool
from app.tools.tool_router import detect_tool_call
from app.services.vision_client import generate_image
from app.services.web_search import needs_web_search, search_web_sync

router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatMessageRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    location: str | None = None
    web_search: bool = False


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

    # Extract/upsert new memories & retrieve top-k relevant memories
    memories = await process_and_retrieve(user_id, req.message, top_k=5)
    user_docs = await list_documents(user_id)
    route = route_knowledge(req.message, has_documents=bool(user_docs))
    rag_hits = await search_knowledge(user_id, req.message, top_k=5) if route in ("rag", "both") else []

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

    web_hits = []
    if req.web_search or route in ("web", "both"):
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

    msg_lower = req.message.lower().strip()
    img_triggers = ("/imagine ", "generate image ", "generate an image ", "create image ", "create an image ", "draw ", "make a picture ")
    if msg_lower.startswith(img_triggers) or "generate image of" in msg_lower or "create an image of" in msg_lower:
        model_choice = "realistic_vision" if any(k in msg_lower for k in ("realistic", "photo", "portrait", "real")) else "juggernaut_xl"
        clean_prompt = req.message
        for prefix in ("/imagine ", "generate image of ", "generate an image of ", "generate image ", "generate an image ", "create image of ", "create an image of ", "create image ", "create an image ", "draw ", "make a picture of ", "make a picture "):
            if msg_lower.startswith(prefix):
                clean_prompt = req.message[len(prefix):].strip()
                break
        try:
            vis = await generate_image(prompt=clean_prompt or req.message, model=model_choice)
            await db.generations.insert_one({
                "user_id": user_id,
                "generation_id": vis["generation_id"],
                "prompt": clean_prompt or req.message,
                "model": model_choice,
                "image_url": vis["image_url"],
                "metadata": vis["metadata"],
                "created_at": datetime.now(timezone.utc),
            })
            reply = f"![Generated Image]({vis['image_url']})\n\n**Model:** {model_choice} | **Seed:** {vis['metadata'].get('seed', 'auto')}"
        except Exception as e:
            reply = f"Image generation failed: {e}"

        new_entries = [
            {"role": "user", "content": req.message, "timestamp": now},
            {"role": "assistant", "content": reply, "timestamp": datetime.now(timezone.utc)},
        ]
        await db.conversations.update_one(
            {"_id": ObjectId(req.conversation_id)},
            {"$push": {"messages": {"$each": new_entries}}, "$set": {"updated_at": datetime.now(timezone.utc)}},
        )
        citations = build_citations(web_hits=web_hits, rag_hits=rag_hits)
        return {"conversation_id": req.conversation_id, "reply": reply, "citations": citations}

    tool_call = detect_tool_call(req.message)
    if tool_call:
        tool_res = execute_tool(tool_call["tool"], tool_call["arguments"])
        if tool_res.get("success"):
            system_prompt += f"\n\nVerified Tool Result ({tool_call['tool']}): {tool_res['result']}. Use this exact result."

    llm_messages = [{"role": "system", "content": system_prompt}]
    llm_messages.extend({"role": m["role"], "content": m["content"]} for m in history[-6:])
    llm_messages.append({"role": "user", "content": req.message})

    task = detect_task(req.message)
    profile = load_profile(task)

    try:
        reply = await generate_reply(
            messages=llm_messages,
            max_new_tokens=user_settings.get("max_new_tokens", profile["max_tokens"]),
            temperature=profile["temperature"],
            top_p=profile["top_p"],
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI Engine error: {e}")

    citations = build_citations(web_hits=web_hits, rag_hits=rag_hits)
    reliability = verify_response(reply, route, citations)
    reply = reliability["reply"]

    new_entries = [
        {"role": "user", "content": req.message, "timestamp": now},
        {"role": "assistant", "content": reply, "timestamp": datetime.now(timezone.utc)},
    ]
    await db.conversations.update_one(
        {"_id": ObjectId(req.conversation_id)},
        {"$push": {"messages": {"$each": new_entries}}, "$set": {"updated_at": datetime.now(timezone.utc)}},
    )

    return {"conversation_id": req.conversation_id, "reply": reply, "citations": citations, "reliability": reliability["action"]}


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
