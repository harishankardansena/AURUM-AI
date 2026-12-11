import re


def detect_tool_call(user_message: str) -> dict | None:
    q = user_message.lower().strip()

    # Percentage: e.g. "15% of 850"
    pct = re.search(r"(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)", q)
    if pct:
        return {
            "tool": "calculator",
            "arguments": {"operation": "percentage", "values": [float(pct.group(1)), float(pct.group(2))]},
        }

    # Average: e.g. "average of 25, 35, 45, 55"
    if "average of" in q or "mean of" in q:
        nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", q)]
        if nums:
            return {"tool": "calculator", "arguments": {"operation": "average", "values": nums}}

    # Direct math expression: e.g. "calculate 17 * 24"
    if q.startswith(("calculate ", "compute ", "eval ")):
        expr = re.sub(r"^(calculate|compute|eval)\s+", "", q)
        if re.search(r"\d", expr) and re.search(r"[+\-*/]", expr):
            return {"tool": "calculator", "arguments": {"operation": "eval", "expression": expr}}

    return None
