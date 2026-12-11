from datetime import datetime, timezone
import re


def _keyword_relevance(query: str, content: str, tags: list[str] | None = None) -> float:
    q_words = set(re.findall(r"[a-z0-9]+", query.lower()))
    if not q_words:
        return 0.0
    c_words = set(re.findall(r"[a-z0-9]+", content.lower()))
    if tags:
        c_words.update(t.lower() for t in tags)
    overlap = len(q_words & c_words)
    return min(1.0, overlap / max(len(q_words), 1))


def _recency_score(updated_at: datetime | None) -> float:
    if not updated_at:
        return 0.5
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)
    age_days = max(0.0, (datetime.now(timezone.utc) - updated_at).total_seconds() / 86400.0)
    return 1.0 / (1.0 + age_days / 7.0)


def score_memory(query: str, mem: dict) -> float:
    """Score = 0.50*R + 0.25*I + 0.15*F + 0.10*C"""
    r = _keyword_relevance(query, mem.get("content", ""), mem.get("tags", []))
    i = min(1.0, max(0.0, mem.get("importance", 5) / 10.0))
    f = _recency_score(mem.get("updated_at") or mem.get("created_at"))
    c = min(1.0, max(0.0, mem.get("confidence", 1.0)))
    return round(0.50 * r + 0.25 * i + 0.15 * f + 0.10 * c, 4)


def rank_memories(query: str, memories: list[dict], top_k: int = 5) -> list[dict]:
    scored = []
    for m in memories:
        s = score_memory(query, m)
        if s >= 0.20:
            scored.append((s, m))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [m for _, m in scored[:top_k]]
