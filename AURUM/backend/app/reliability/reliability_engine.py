from app.reliability.decision_engine import decide_action
from app.reliability.evidence_checker import check_citations
from app.reliability.uncertainty_detector import detect_uncertainty


def verify_response(reply: str, route: str, citations: list[dict]) -> dict:
    citation_check = check_citations(reply, citations)
    uncertainty = detect_uncertainty(route, citations)
    action = decide_action(citation_check, uncertainty)

    final_reply = reply
    if action == "qualify" and "Note:" not in reply:
        final_reply += "\n\n*Note: Live external sources were unavailable for this query; please verify current details.*"

    return {
        "reply": final_reply,
        "action": action,
        "citations_valid": citation_check["citations_valid"],
        "unverified_urls": citation_check["unverified_urls"],
    }
