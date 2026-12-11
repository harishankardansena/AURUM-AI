from app.tools.calculator.calculator import run_calculator
from app.tools.python.sandbox import run_python_sandbox

TOOL_REGISTRY = {
    "calculator": {
        "permission": "calculate",
        "fn": run_calculator,
        "description": "Deterministic arithmetic, percentages, average, and sum.",
    },
    "python_sandbox": {
        "permission": "execute",
        "fn": run_python_sandbox,
        "description": "Isolated Python execution with 5s timeout.",
    },
}
