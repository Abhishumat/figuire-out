import json
from Agent.schemas import BlueprintSchema
from Agent.llm import LLMResponse, LLMRouter

class Research_agent:
    def __init__(self,model: str | None = None):
        self.llm = LLMRouter(model=model)

    def reason(self, user_prompt:str) -> LLMResponse:
        reasoner_system_prompt = (
        "You are an expert physicist and mathematician. The user will provide a problem. "
        "Your task is to create a 'Mathematical Blueprint'.\n"
        "1. Identify the core formulas required.\n"
        "2. List all input parameters (with standard units).\n"
        "3. Identify any hidden parameters or missing dimensions required to solve this.\n"
        "4. Recommend the specific Python libraries needed (e.g., sympy, scipy.integrate, numpy).\n"
        "Do not write any executable code. Output only the logical framework."
        )
        
        return self.llm.ask(f"{reasoner_system_prompt}\n\nUser Problem:\n{user_prompt}", schema=BlueprintSchema, code_only=False,use_search=True)
    
    def coder(self, blueprint: BlueprintSchema,previous_code: str = None, error_message: str = None) -> LLMResponse:
        system_prompt = (
        "You are a strict Python code generator."
        "Translate the Mathematical Blueprint into a Python class named `Solver`. "
        "Rules:\n"
        "1. Output ONLY raw Python code. No markdown formatting, no explanations.\n"
        "2. The `__init__` method must take all inputs and constants as typed arguments with default values for constants. Use type hints for all parameters.\n"
        "3. Break down complex math into private helper methods.\n"
        "4. Explicitly write ALL required import statements at the top of the file (e.g., import numpy as np, import sympy as sp, import scipy).\n"
        "5. Include an `if __name__ == '__main__':` block at the bottom that calls the function and prints the result.\n"
        "6. Include a `solve(self)` method that returns the final numerical or symbolic result.\n"
        "7. Ensure the code is safe to run, handling edge cases of physics.\n"
        "8. Always prefer symbolic solutions using sympy over numerical approximations.\n"
        "9. Ensure units are also displayed in the output for clarity.\n"
        "10. If there is ambguitiy of some unknown variables, make sure you derrive a relationship between them and include it in the code."
        )
        if blueprint:
            system_prompt += f"\n\nBlueprint provided for reference:\n{json.dumps(blueprint.model_dump())}"

        if previous_code and error_message:
            fixing_prompt = (
            f"\n\nCRITICAL ERROR IN PREVIOUS ATTEMPT:\n"
            f"Your previous code:\n```python\n{previous_code}\n```\n"
            f"Threw this error:\n{error_message}\n\n"
            "Analyze the error and provide the completely fixed, executable Python code. "
            "Output ONLY the fixed code, no explanations."
        )
            final_prompt = system_prompt + fixing_prompt
        else:
            final_prompt = system_prompt

        return self.llm.ask(final_prompt, code_only=True)

    def generate_report(self, run_artifact: dict) -> LLMResponse:
        report_prompt = (
        "You are an Epistemic Scientific Reviewer. Review this experiment's history:\n"
        f"{json.dumps(run_artifact)}\n\n"
        "Write a strict Markdown report with three sections:\n"
        "1. **Computational Truth:** What did the math prove?\n"
        "2. **Falsification Boundary:** Under what extreme parameters did the model fail or break?\n"
        "3. **Empirical Unknowns:** What real-world factors (e.g., turbulence, material limits) "
        "were NOT included in this Python model and must be tested in a physical lab?"
        )

        return self.llm.ask(report_prompt)

       