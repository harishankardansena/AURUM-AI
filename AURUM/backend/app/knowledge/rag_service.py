from datetime import datetime, timezone
import math
import re
from bson import ObjectId
from app.database.mongodb import get_db


def chunk_text(text: str, chunk_size: int = 600, overlap: int = 100) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks


def _tokenize(text: str) -> dict[str, float]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    freq: dict[str, float] = {}
    for w in words:
        freq[w] = freq.get(w, 0.0) + 1.0
    norm = math.sqrt(sum(v * v for v in freq.values())) or 1.0
    return {k: v / norm for k, v in freq.items()}


def _cosine_sim(a: dict[str, float], b: dict[str, float]) -> float:
    return sum(v * b.get(k, 0.0) for k, v in a.items())


async def ingest_document(user_id: str, filename: str, text: str) -> dict:
    db = get_db()
    now = datetime.now(timezone.utc)
    doc_res = await db.documents.insert_one({
        "user_id": user_id,
        "filename": filename,
        "created_at": now,
    })
    doc_id = str(doc_res.inserted_id)

    chunks = chunk_text(text)
    if chunks:
        chunk_docs = [
            {
                "user_id": user_id,
                "document_id": doc_id,
                "filename": filename,
                "chunk_index": idx,
                "text": chunk,
                "tokens": _tokenize(chunk),
                "created_at": now,
            }
            for idx, chunk in enumerate(chunks)
        ]
        await db.knowledge_chunks.insert_many(chunk_docs)

    return {"document_id": doc_id, "filename": filename, "chunks": len(chunks)}


async def search_knowledge(user_id: str, query: str, top_k: int = 3) -> list[dict]:
    db = get_db()
    q_vec = _tokenize(query)
    if not q_vec:
        return []

    cursor = db.knowledge_chunks.find({"user_id": user_id})
    scored = []
    async for chunk in cursor:
        score = _cosine_sim(q_vec, chunk.get("tokens", {}))
        if score > 0.05:
            scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {"filename": c["filename"], "text": c["text"], "score": round(s, 3)}
        for s, c in scored[:top_k]
    ]


async def list_documents(user_id: str) -> list[dict]:
    db = get_db()
    cursor = db.documents.find({"user_id": user_id}).sort("created_at", -1)
    return [
        {"id": str(d["_id"]), "filename": d["filename"], "created_at": d.get("created_at")}
        async for d in cursor
    ]


async def delete_document(user_id: str, document_id: str) -> bool:
    db = get_db()
    res = await db.documents.delete_one({"_id": ObjectId(document_id), "user_id": user_id})
    if res.deleted_count > 0:
        await db.knowledge_chunks.delete_many({"document_id": document_id, "user_id": user_id})
        return True
    return False
