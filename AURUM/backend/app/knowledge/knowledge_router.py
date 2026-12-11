from app.services.web_search import needs_web_search

RAG_TRIGGERS = (
    "my document", "my file", "uploaded", "pdf", "docx", "xlsx",
    "in my notes", "my knowledge", "according to my", "compare my",
)


def route_knowledge(query: str, has_documents: bool = False) -> str:
    """Returns 'internal', 'web', 'rag', or 'both'."""
    q = query.lower()
    use_web = needs_web_search(q)
    use_rag = has_documents and any(t in q for t in RAG_TRIGGERS)

    if use_web and use_rag:
        return "both"
    if use_rag:
        return "rag"
    if use_web:
        return "web"
    return "internal"
