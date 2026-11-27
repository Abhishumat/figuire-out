import sys, os, subprocess
import ast, traceback
from datetime import datetime


class Sandbox:
    def __init__(self, timeout=15):
        self.timeout = timeout
        self.timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    def check_syntax(self, code: str) -> dict:
            """Instantly checks for syntax errors without executing the code."""
            try:
                ast.parse(code)
                return {"valid": True, "error": None}
            except SyntaxError as e:
                error_details = traceback.format_exc(limit=0)
                return {"valid": False, "error": error_details}

    def execute(self, code: str, blueprint: str) -> dict:
        """Executes the code in a sandboxed subprocess and captures output or errors."""

        os.makedirs("Sandbox", exist_ok=True)
        sim_file = f"Sandbox/physics_model_{self.timestamp}.py"
        with open(sim_file, "w",encoding="utf-8") as f:
            f.write(code)

        try:
            result = subprocess.run(
                [sys.executable, sim_file],
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            return {
                "success": result.returncode == 0,
                "output": result.stdout.strip() if result.returncode == 0 else result.stderr.strip(),
                "code": code,
                "logical_blueprint": blueprint
            }
        
        except subprocess.TimeoutExpired:
            return {
                "success": False, 
                "output": "Timeout Exceeded.", 
                "code": code,
                "logical_blueprint": blueprint
            }
    
    