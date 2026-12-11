import ast
import operator
import re
import statistics

SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


def _eval_node(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in SAFE_OPS:
        return SAFE_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_OPS:
        return SAFE_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("Unsupported expression")


def run_calculator(operation: str = "eval", expression: str = "", values: list[float] | None = None) -> dict:
    try:
        if operation == "average" and values:
            return {"success": True, "result": round(statistics.mean(values), 6)}
        if operation == "sum" and values:
            return {"success": True, "result": sum(values)}
        if operation == "percentage" and values and len(values) == 2:
            # values = [percent, total]
            return {"success": True, "result": round((values[0] / 100.0) * values[1], 6)}
        if expression:
            cleaned = re.sub(r"[^0-9+\-*/().% ]", "", expression)
            tree = ast.parse(cleaned, mode="eval")
            return {"success": True, "result": _eval_node(tree.body)}
        return {"success": False, "error": "Invalid calculator arguments"}
    except Exception as e:
        return {"success": False, "error": str(e)}
