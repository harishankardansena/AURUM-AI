from ddgs import DDGS

LIVE_TRIGGERS = (
    "trending", "latest", "news", "today", "current", "right now",
    "abhi", "aaj", "2026", "weather", "price", "score", "live",
    "reddit", "r/", "best", "top ", "sites", "recommend",
    "who is", "who are", "minister", "president", "ceo of", "winner", "kaun hai",
)


def needs_web_search(query: str) -> bool:
    q = query.lower()
    return any(t in q for t in LIVE_TRIGGERS)


def search_web_sync(query: str, max_results: int = 3) -> list[dict]:
    try:
        q = query
        if "weather" not in query.lower() and "mausam" not in query.lower() and "reddit" not in query.lower():
            q = f"{query} site:reddit.com"
        elif "reddit" in query.lower() or "r/" in query.lower():
            q = f"site:reddit.com {query}"
        with DDGS(timeout=4) as ddgs:
            results = list(ddgs.text(q, max_results=max_results))
        return [
            {"title": r.get("title", ""), "body": r.get("body", "")[:400], "href": r.get("href", "")}
            for r in results
        ]
    except Exception:
        return []
