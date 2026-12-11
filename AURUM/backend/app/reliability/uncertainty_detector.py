def detect_uncertainty(route: str, citations: list[dict]) -> str | None:
    """Detect when external knowledge was needed but no sources were retrieved."""
    if route in ("web", "rag", "both") and not citations:
        return "no_reliable_evidence"
    return None
