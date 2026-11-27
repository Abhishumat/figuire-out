import sys, os, subprocess
import ast, traceback
from datetime import datetime


class Sandbox:
    def __init__(self, timeout: int = 20):
        self.timeout = timeout
        self.timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    def check_syntax(self, code: str) -> dict:
        """Instantly checks for syntax errors without executing the code."""
        try:
            ast.parse(code)
            return {"valid": True, "error": None}
        except SyntaxError:
            return {"valid": False, "error": traceback.format_exc(limit=0)}

    def execute(self, code: str, prefix: str = "physics_model") -> dict:
        """Executes generated Python code in a subprocess and returns output + module_name."""
       
        os.makedirs("Sandbox", exist_ok=True)
        module_name = f"{prefix}_{self.timestamp}"
        sim_file = f"Sandbox/{module_name}.py"

        with open(sim_file, "w", encoding="utf-8") as f:
            f.write(code)

        try:
            result = subprocess.run(
                [sys.executable, sim_file],
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
            return {
                "success": result.returncode == 0,
                "output": result.stdout.strip() if result.returncode == 0 else result.stderr.strip(),
                "code": code,
                "module_name": module_name,
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "output": f"Timeout Exceeded ({self.timeout}s).",
                "code": code,
                "module_name": module_name,
            }