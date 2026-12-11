import subprocess
import sys

BLOCKED_PATTERNS = ("os.system", "subprocess", "shutil.rmtree", "eval(", "exec(", "__import__")


def run_python_sandbox(code: str, timeout_s: int = 5) -> dict:
    for bad in BLOCKED_PATTERNS:
        if bad in code:
            return {"success": False, "error": f"Blocked unsafe operation: {bad}"}
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", code],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        if proc.returncode != 0:
            return {"success": False, "error": proc.stderr.strip() or "Execution failed"}
        return {"success": True, "result": proc.stdout.strip()}
    except subprocess.TimeoutExpired:
        return {"success": False, "error": f"Execution timed out after {timeout_s}s"}
    except Exception as e:
        return {"success": False, "error": str(e)}
