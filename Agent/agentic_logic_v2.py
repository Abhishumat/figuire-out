
from google import genai
from google.genai.errors import APIError
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type
from dotenv import load_dotenv
import ast
import traceback

import sys, os , subprocess

from pydantic import BaseModel, Field
from typing import List, Optional

from datetime import datetime
import json
from logging.handlers import RotatingFileHandler
import logging


class Parameter(BaseModel):
    name: str
    type: str # e.g., "float", "sp.Symbol"
    unit: Optional[str]
    description: str

class Constant(BaseModel):
    name: str
    value: float
    unit: str
    description: str

class BlueprintSchema(BaseModel):
    is_valid_physics_problem: bool
    goal: str
    methodology: str
    core_formulas: List[str]
    
    # Explicitly separate inputs from constants
    input_parameters: List[Parameter] 
    constants: List[Constant] 
    
    # Crucial for problems like the vertical rocket launch or falling chain
    hidden_parameters: List[str] 
    # Crucial for Stage 2 to know what to import
    required_libraries: List[str] 
    # Helps Stage 2 write safe code (e.g., checking for divide-by-zero)
    constraints_and_edge_cases: List[str]

class Research_agent:
    def __init__(self,model_name):
        load_dotenv()
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        self.model_name = model_name
    
    @retry(
        wait=wait_exponential(multiplier=2, min=4, max=16),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type(APIError)
    )

    def reason(self, user_prompt:str) -> BlueprintSchema:
        reasoner_system_prompt = (
        "You are an expert physicist and mathematician. The user will provide a problem. "
        "Your task is to create a 'Mathematical Blueprint'.\n"
        "1. Identify the core formulas required.\n"
        "2. List all input parameters (with standard units).\n"
        "3. Identify any hidden parameters or missing dimensions required to solve this.\n"
        "4. Recommend the specific Python libraries needed (e.g., sympy, scipy.integrate, numpy).\n"
        "Do not write any executable code. Output only the logical framework."
        )
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=f"{reasoner_system_prompt}\n\nProblem: {user_prompt}",
            config = {
                # 1. Instructs the model to output raw JSON text instead of Markdown/prose.
                "response_mime_type": "application/json",
                
                # 2. Forces the model to strictly adhere to your Pydantic model's structural rules.
                "response_schema": BlueprintSchema,
            }
        )
        return BlueprintSchema.model_validate_json(response.text)
    
    @retry(
        wait=wait_exponential(multiplier=2, min=4, max=16),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type(APIError)
    )

    def coder(self, blueprint: BlueprintSchema,previous_code: str = None, error_message: str = None) -> str:
        system_prompt = (
        "You are a strict Python code generator."
        "Translate the Mathematical Blueprint into a Python class named `Solver`. "
        "Rules:\n"
        "1. Output ONLY raw Python code. No markdown formatting, no explanations.\n"
        "2. The `__init__` method must take all inputs and constants as typed arguments with default values for constants. Use type hints for all parameters.\n"
        "3. Break down complex math into private helper methods.\n"
        "4. Assume `numpy as np`, `sympy as sp`, and `scipy` are imported. Include all other necessary import statements at the top in a single line.\n"
        "5. Include an `if __name__ == '__main__':` block at the bottom that calls the function and prints the result.\n"
        "6. Include a `solve(self)` method that returns the final numerical or symbolic result.\n"
        "7. Ensure the code is safe to run, handling edge cases of physics.\n"
        "8. Always prefer symbolic solutions using sympy over numerical approximations.\n"
        "9. Ensure units are also displayed in the output for clarity.\n"
        "10. If there is ambguitiy of some unknown variables, make sure you derrive a relationship between them and include it in the code."
        )

        if previous_code and error_message:
            fixing_prompt = (
            f"\n\nCRITICAL ERROR IN PREVIOUS ATTEMPT:\n"
            f"Your previous code:\n```python\n{previous_code}\n```\n"
            f"Threw this error:\n{error_message}\n\n"
            "Analyze the error and provide the completely fixed, executable Python code. "
            "Output ONLY the fixed code, no explanations."
            "Blueprint provided for reference:"
        )
            final_prompt = system_prompt + fixing_prompt
        else:
            final_prompt = system_prompt

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=f"{final_prompt}\nBlueprint:\n{blueprint.model_dump_json(indent=2)}"
        )
        
        # Clean markdown if present
        code = response.text.strip()
        if code.startswith("```"):
            code = code.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        return code


    def generate_report(self, run_artifact: dict) -> str:
        report_prompt = (
        "You are an Epistemic Scientific Reviewer. Review this experiment's history:\n"
        f"{json.dumps(run_artifact)}\n\n"
        "Write a strict Markdown report with three sections:\n"
        "1. **Computational Truth:** What did the math prove?\n"
        "2. **Falsification Boundary:** Under what extreme parameters did the model fail or break?\n"
        "3. **Empirical Unknowns:** What real-world factors (e.g., turbulence, material limits) "
        "were NOT included in this Python model and must be tested in a physical lab?"
        )
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=f"{report_prompt}" 
        )
                
        # Clean markdown if present
        report = response.text.strip()
        if report.startswith("```"):
            report = report.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        return report

class Sandbox:
    def __init__(self, timeout=15):
        self.timeout = timeout
        self.timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    def execute(self, code: str, blueprint: str) -> dict:
        default_libraries = "import numpy as np, sympy as sp, scipy"
        os.makedirs("Sandbox", exist_ok=True)
        sim_file = f"Sandbox/physics_model_{self.timestamp}.py"
        with open(sim_file, "w") as f:
            f.write(default_libraries + "\n")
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
    def check_syntax(self, code: str) -> dict:
        """Instantly checks for syntax errors without executing the code."""
        try:
            # ast.parse reads the code and checks if it is valid Python
            ast.parse(code)
            return {"valid": True, "error": None}
        except SyntaxError as e:
            # If invalid, capture the exact line and error
            error_details = traceback.format_exc(limit=0)
            return {"valid": False, "error": error_details}
        
class Orchestrator:
    """Ties the agent and sandbox together.
       Includes logging and error handling.
    """
    
    def __init__(self, model_name="gemini-3.8-flash"):
        self.agent = Research_agent(model_name)
        self.sandbox = Sandbox()

        os.makedirs("Logs", exist_ok=True)
        self.logger = logging.getLogger("FiguireLogger")
        
        if not self.logger.handlers:
            self.logger.setLevel(logging.DEBUG)
            
            # File Handler 
            file_handler = RotatingFileHandler("Logs/app.log", maxBytes=5*1024*1024, backupCount=5)
            file_handler.setLevel(logging.DEBUG)

            # Console Handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)

            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            # Same formatter to both handlers
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            
            # 4. Add both handlers to the logger
            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)

    def solve(self, prompt: str):
        code = None
        result = None
        run_timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        
        run_artifact = {
            "timestamp": run_timestamp,
            "prompt": prompt,
            "blueprint": None,
            "code": None,
            "execution_success": False,
            "output": None,
            "stage_failed_at": None
        }
        
        try:
            self.logger.info("1. Reasoning...")
            run_artifact["stage_failed_at"] = "Reasoning"
            blueprint = self.agent.reason(prompt)
            run_artifact["blueprint"] = blueprint.model_dump()


            if not blueprint.is_valid_physics_problem:
                run_artifact["output"] = "Agent determined this is not a valid physics problem."
                run_artifact["stage_failed_at"] = "Invalid Problem"
                return run_artifact

            self.logger.info("2. Generating Code Class...")
            run_artifact["stage_failed_at"] = "Code Generation"

            
            attempt,max_attempts = 1,3
            current_code = None
            current_error = None

            while attempt <= max_attempts:
                self.logger.info(f"Attempt : {attempt}/{max_attempts}")
                
                # 1. Generate code (passes None on the first loop, passes errors on subsequent loops)
                current_code = self.agent.coder(blueprint, current_code, current_error)
                
                # 2. Fast Linter Check (Saves time & compute)
                syntax_check = self.sandbox.check_syntax(current_code)
                if not syntax_check["valid"]:
                    self.logger.warning(f"Syntax Error caught by Linter: {syntax_check['error']}")
                    current_error = f"SyntaxError: {syntax_check['error']}"
                    attempt += 1
                    continue # Instantly loops back to the Coder without executing!

                # 3. Sandbox Execution (If syntax is valid)
                self.logger.info("3. Executing in Sandbox...")
                run_artifact["stage_failed_at"] = "Sandbox Execution"
                run_artifact["code"] = code
                result = self.sandbox.execute(current_code, str(blueprint))
                run_artifact["execution_success"] = result["success"]
                run_artifact["output"] = result["output"]
                
                if result["success"]:
                    run_artifact["stage_failed_at"] = None
                    self.logger.info("Execution Successful!")
                    self.logger.info(f"Output: {result['output']}")
                    break
                else:
                    # Code ran, but threw a runtime error (e.g., divided by zero, missing module)
                    self.logger.warning(f"Runtime Error: {result['output']}")
                    current_error = result['output']
                    attempt += 1

            # Check if it failed all 3 attempts
            if attempt > max_attempts:
                self.logger.error("Agent failed to write working code after 3 attempts.")
                return run_artifact # THIS WORKS W FINALLY PERFECTLY
        
        except Exception as e:
            run_artifact["execution_success"] = False
            run_artifact["output"] = f"System Error: {str(e)}"
            
            self.logger.exception(f"An unexpected error occurred during execution: {e}")
            self.logger.error("Execution Failed.")
            if result and "output" in result:
                self.logger.error(f"Error Output: {result['output']}")

        finally:
            if code:
                self.logger.debug(f"Generated Code:\n{code}")
            if result:
                self.logger.debug(f"Raw Execution Result: {result}")
            
            os.makedirs("History", exist_ok=True)
            log_file = os.path.join("History", f"result_history_{run_timestamp}.json")
            with open(log_file, "w") as f:
                json.dump(run_artifact, f, indent=4)
               
        return run_artifact

if __name__ == "__main__":

    orchestrator = Orchestrator(model_name= "gemini-3.8-flash")
    user_prompt = "At what wind speed does a 30-degree launch angle stop being optimal?"
    
    orchestrator.solve(user_prompt)