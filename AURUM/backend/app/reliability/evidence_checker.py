import re


def check_citations(reply: str, citations: list[dict]) -> dict:
    """Verify that any URLs cited in the reply actually exist in retrieved citations."""
    cited_urls = set(re.findall(r"https?://[^\s)\]>]+", reply))
    valid_urls = {c["url"] for c in citations if c.get("url")}
    unverified_urls = [u for u in cited_urls if u not in valid_urls]
    return {
        "cited_count": len(cited_urls),
        "unverified_urls": unverified_urls,
        "citations_valid": len(unverified_urls) == 0,
    }
