from app.tools.permission_manager import is_permitted
from app.tools.registry import TOOL_REGISTRY


def execute_tool(tool_name: str, arguments: dict) -> dict:
    tool = TOOL_REGISTRY.get(tool_name)
    if not tool:
        return {"success": False, "error": f"Unknown tool: {tool_name}"}
    if not is_permitted(tool["permission"]):
        return {"success": False, "error": f"Permission denied: {tool['permission']}"}
    return tool["fn"](**arguments)
