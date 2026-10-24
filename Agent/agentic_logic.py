import os

from google import genai
import subprocess
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from google.genai.errors import APIError  # Official SDK exception
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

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
    def __init__(self,model_name="gemini-3.8-flash"):
        self.client = genai.Client()
        self.model_name = model_name
    
    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(4),
        retry=retry_if_exception_type(APIError)
    )
    
    def reason(self, user_prompt:str) -> str:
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
        return response.text
    
    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(4),
        retry=retry_if_exception_type(APIError)
    )

    def coder(self, blueprint:str) -> str:
        coder_system_prompt = (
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
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=f"{coder_system_prompt}\n\nBlueprint:\n{blueprint}"
        )
        
        # Clean markdown if present
        code = response.text.strip()
        if code.startswith("```"):
            code = code.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        return code

class Sandbox:
    def __init__(self, timeout=15):
        self.timeout = timeout
        self.timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    def execute(self, code: str, blueprint: str) -> dict:
        default_libraries = "import numpy as np, sympy as sp, scipy"
        os.makedirs("Sandbox", exist_ok=True)
        temp_file = f"Sandbox\\physics_model_{self.timestamp}.py"
        with open(temp_file, "w") as f:
            f.write(default_libraries + "\n")
            f.write(code)

        try:
            result = subprocess.run(
                ["python", temp_file],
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

class Orchestrator:
    """Ties the agent and sandbox together."""
    
    def __init__(self, model_name="gemini-3.8-flash"):
        self.agent = Research_agent(model_name)
        self.sandbox = Sandbox()
        self.timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    def solve(self, prompt: str):
        print("1. Reasoning...")
        blueprint = self.agent.reason(prompt)
        
        print("2. Generating Code Class...")
        code = self.agent.coder(blueprint)
        
        print("3. Executing in Sandbox...")
        result = self.sandbox.execute(code, str(blueprint))

        os.makedirs("Logs", exist_ok=True)
        with open(f"Logs\\result_log_{self.timestamp}.txt", "w") as log_file:
            log_file.write(f"Timestamp: {self.timestamp}\n")
            log_file.write(f"Prompt: {prompt}\n")
            log_file.write(f"Blueprint: {blueprint}\n")
            log_file.write(f"Code:\n{code}\n")
            log_file.write(f"Execution Result: {result}\n")

        
        if result["success"]:
            print("\nExecution Successful! Output:")
            print(result["output"])
        else:
            print("\nExecution Failed. Error:")
            print(result["output"])
        
        return result

if __name__ == "__main__":
    orchestrator = Orchestrator(model_name= "gemini-3.8-flash")
    user_prompt = "At what wind speed does a 30-degree launch angle stop being optimal?"
    
    orchestrator.solve(user_prompt)