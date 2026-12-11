import json
from pathlib import Path

CONFIG_DIR = Path(__file__).resolve().parents[1] / "configurations"

TASK_KEYWORDS = {
    "coding": ("code", "python", "javascript", "react", "bug", "error", "sql", "api", "function", "script"),
    "reasoning": ("why", "prove", "logic", "solve", "calculate", "math", "compare", "analyze", "step by step"),
    "creative": ("story", "poem", "write a", "script", "caption", "creative", "brainstorm", "tagline"),
}


def detect_task(user_message: str) -> str:
    q = user_message.lower()
    for task, keywords in TASK_KEYWORDS.items():
        if any(k in q for k in keywords):
            return task
    return "conversation"


def load_profile(task: str) -> dict:
    path = CONFIG_DIR / f"{task}.json"
    if not path.exists():
        path = CONFIG_DIR / "baseline.json"
    return json.loads(path.read_text(encoding="utf-8"))
