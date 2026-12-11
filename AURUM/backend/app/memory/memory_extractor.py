def extract_memories(user_message: str) -> list[dict]:
    """Extract structured memories across the 5 categories from a user message."""
    text = user_message.strip()
    lower = text.lower()
    if len(text) > 400 or len(text) < 6:
        return []

    extracted = []

    if any(t in lower for t in ("i prefer ", "always ", "explain ", "short answers", "step-by-step")):
        extracted.append({
            "memory_type": "preference",
            "category": "user_profile",
            "content": text,
            "importance": 8,
            "confidence": 0.95,
            "tags": ["preference", "communication"],
        })
    elif any(t in lower for t in ("my name is ", "mera naam ", "i live in ", "i work as ", "remember that ")):
        extracted.append({
            "memory_type": "fact",
            "category": "important_facts",
            "content": text,
            "importance": 9,
            "confidence": 1.0,
            "tags": ["fact", "profile"],
        })
    elif any(t in lower for t in ("building ", "project ", "architecture", "mongodb", "kaggle", "aurum")):
        extracted.append({
            "memory_type": "project",
            "category": "project_memory",
            "content": text,
            "importance": 8,
            "confidence": 0.9,
            "tags": ["project", "architecture"],
        })

    return extracted


def is_forget_request(user_message: str) -> bool:
    lower = user_message.lower()
    return any(t in lower for t in ("forget ", "bhool ja", "delete memory"))
