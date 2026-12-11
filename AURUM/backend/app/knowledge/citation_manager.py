from datetime import datetime, timezone


def build_citations(web_hits: list[dict] | None = None, rag_hits: list[dict] | None = None) -> list[dict]:
    now = datetime.now(timezone.utc).isoformat()
    citations = []
    idx = 1

    for w in (web_hits or []):
        citations.append({
            "source_id": f"src_{idx:03d}",
            "source_type": "web",
            "title": w.get("title", "Web Source"),
            "url": w.get("href"),
            "document_id": None,
            "page_number": None,
            "retrieved_at": now,
            "content": w.get("body", ""),
        })
        idx += 1

    for r in (rag_hits or []):
        citations.append({
            "source_id": f"src_{idx:03d}",
            "source_type": "document",
            "title": r.get("filename", "Uploaded Document"),
            "url": None,
            "document_id": r.get("document_id"),
            "page_number": r.get("page_number"),
            "retrieved_at": now,
            "content": r.get("text", ""),
        })
        idx += 1

    return citations
