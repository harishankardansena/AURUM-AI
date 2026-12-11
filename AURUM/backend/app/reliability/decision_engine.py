def decide_action(citation_check: dict, uncertainty: str | None) -> str:
    if uncertainty == "no_reliable_evidence":
        return "qualify"
    if not citation_check.get("citations_valid", True):
        return "revise"
    return "accept"
