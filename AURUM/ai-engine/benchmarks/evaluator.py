def score_response(prompt_item: dict, response: str, latency_s: float) -> dict:
    expected = prompt_item.get("expected_keywords", [])
    lower = response.lower()
    hits = sum(1 for kw in expected if kw.lower() in lower)
    keyword_score = hits / len(expected) if expected else (1.0 if len(response.strip()) > 10 else 0.0)
    return {
        "id": prompt_item["id"],
        "category": prompt_item["category"],
        "keyword_score": round(keyword_score, 2),
        "latency_s": round(latency_s, 3),
        "chars": len(response),
    }
