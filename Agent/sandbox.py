import sys, os, subprocess
import ast, traceback
from datetime import datetime
import time
import psutil
from pathlib import Path


class Sandbox:
    
    ALLOWED_MODULES = {
        "math", "cmath", "statistics", "random", "json", "decimal",
        "fractions", "typing", "dataclasses", "itertools", "functools",
        "numpy", "scipy", "sympy","warnings","copy"
    }
    FORBIDDEN_CALLS = {
        "eval", "exec", "compile", "__import__", "open", "input",
        "getattr", "setattr", "delattr", "globals", "locals", "vars",
        "dir", "breakpoint", "exit", "quit",
    }
    FORBIDDEN_NAMES = {"__builtins__", "__import__", "__loader__", "__spec__"}
    ALLOWED_DUNDERS = {"__init__", "__call__"}
    
    def __init__(self, timeout: int = 25, max_memory_mb: int = 512):
        self.timeout = timeout
        self.max_memory_bytes = max_memory_mb * 1024 * 1024

    def check_syntax(self, code: str,extra_allowed_modules: set[str] | None = None) -> dict:
        """Instantly checks for syntax errors without executing the code."""
        try:
            tree =ast.parse(code)
        except SyntaxError:
            return {"valid": False, "error": traceback.format_exc(limit=0)}
        
        allowed = self.ALLOWED_MODULES | (extra_allowed_modules or set())
        
        for node in ast.walk(tree):
            # 1. Enforce strict module import allowlist
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top_pkg = alias.name.split(".")[0]
                    if top_pkg not in allowed:
                        return {"valid": False, "error": f"SecurityError: Import '{alias.name}' is not allowed."}

            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    top_pkg = node.module.split(".")[0]
                    if top_pkg not in allowed:
                        return {"valid": False, "error": f"SecurityError: Import from '{node.module}' is not allowed."}
                else:
                    return {"valid": False, "error": "SecurityError: Relative imports are not allowed."}

            # 2. Block dangerous builtin function calls
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in self.FORBIDDEN_CALLS:
                    return {"valid": False, "error": f"SecurityError: Call to '{node.func.id}()' is blocked."}

            # 3. Block dunder attribute hierarchy escapes (e.g., __class__.__subclasses__)
            elif isinstance(node, ast.Attribute):
                if node.attr.startswith("__") and node.attr not in self.ALLOWED_DUNDERS:
                    return {"valid": False, "error": f"SecurityError: Access to '{node.attr}' is blocked."}

            # 4. Block direct access to __builtins__ / __import__
            elif isinstance(node, ast.Name) and node.id in self.FORBIDDEN_NAMES:
                return {"valid": False, "error": f"SecurityError: Access to '{node.id}' is blocked."}

        return {"valid": True, "error": None}
    
    @staticmethod
    def _sanitized_env() -> dict[str, str]:
        """Layer 2: Strip API keys/secrets so child code cannot read .env credentials."""
        secret_markers = ("KEY", "SECRET", "TOKEN", "PASS", "AUTH")
        return {
            k: v for k, v in os.environ.items()
            if not any(marker in k.upper() for marker in secret_markers)
        }

    @staticmethod
    def _prune_old_files(max_files: int = 20) -> None:
        sandbox_dir = Path("Sandbox")
        if not sandbox_dir.exists():
            return
        files = sorted(sandbox_dir.glob("*.py"), key=lambda p: p.stat().st_mtime)
        if len(files) > max_files:
            for old_file in files[:-max_files]:
                try:
                    old_file.unlink()
                except OSError:
                    pass

    def execute(self, code: str, prefix: str = "physics_model",run_id : str | None = None) -> dict:
        """Executes generated Python code in a subprocess and returns output + module_name."""

        os.makedirs("Sandbox", exist_ok=True)
        self._prune_old_files(max_files=20)

        tag = run_id or datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        module_name = f"{prefix}_{tag}"
        sim_file = f"{module_name}.py"
        sim_path = os.path.join("Sandbox", sim_file)

        with open(sim_path, "w", encoding="utf-8") as f:
            f.write(code)
            
        proc = subprocess.Popen(
            [sys.executable, sim_file],
            cwd="Sandbox",
            env=self._sanitized_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        ps_proc = psutil.Process(proc.pid)
        start = time.monotonic()

        try:
            while proc.poll() is None:
                if time.monotonic() - start > self.timeout:
                    proc.kill()
                    return {
                        "success": False,
                        "output": f"Timeout Exceeded ({self.timeout}s).",
                        "code": code,
                        "module_name": module_name,
                    }
                try:
                    if ps_proc.memory_info().rss > self.max_memory_bytes:
                        proc.kill()
                        return {
                            "success": False,
                            "output": f"MemoryError: Exceeded {self.max_memory_bytes // (1024 * 1024)} MB cap.",
                            "code": code,
                            "module_name": module_name,
                        }
                except psutil.NoSuchProcess:
                    break
                time.sleep(0.05)

            stdout, stderr = proc.communicate(timeout=2)
            return {
                "success": proc.returncode == 0,
                "output": stdout.strip() if proc.returncode == 0 else stderr.strip(),
                "code": code,
                "module_name": module_name,
            }
        finally:
            if proc.poll() is None:
                proc.kill()