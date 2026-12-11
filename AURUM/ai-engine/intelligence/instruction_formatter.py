def format_messages(
    system_prompt: str,
    user_message: str,
    history: list[dict] | None = None,
    disable_thinking: bool = True,
) -> list[dict]:
    prefix = "/no_think\n" if disable_thinking and "/no_think" not in system_prompt else ""
    messages = [{"role": "system", "content": f"{prefix}{system_prompt}"}]
    if history:
        messages.extend({"role": m["role"], "content": m["content"]} for m in history)
    messages.append({"role": "user", "content": user_message})
    return messages
