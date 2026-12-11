from intelligence.system_prompt import SYSTEM_PROMPT_V0_1

PROMPTS = {
    "v0.1": SYSTEM_PROMPT_V0_1,
}


def get_system_prompt(version: str = "v0.1") -> str:
    return PROMPTS.get(version, SYSTEM_PROMPT_V0_1)


def list_versions() -> list[str]:
    return list(PROMPTS.keys())
