import json
from Agent.schemas import BlueprintSchema
from Agent.llm import LLMResponse, LLMRouter

class ResearchAgent:
    def __init__(self,model: str | None = None):
        self.llm = LLMRouter(model=model)

    def reason(self, user_prompt:str, use_search: bool = True) -> LLMResponse:
        reasoner_system_prompt = (
        "You are an expert physicist and mathematician. The user will provide a problem. "
        "Your task is to create a 'Mathematical Blueprint'.\n"
        "1. Identify the core formulas required.\n"
        "2. List all input parameters (with standard units).\n"
        "3. Identify any hidden parameters or missing dimensions required to solve this.\n"
        "4. Recommend the specific Python libraries needed (e.g., sympy, scipy.integrate, numpy).\n"
        "Do not write any executable code. Output only the logical framework."
        "Verify real-world data to retrieve real material_limits (melting point, dielectric breakdown, yield stress, resistivity) and theoretical_limits (conservation laws, Carnot/Betz/Child-Langmuir ceilings)."
        "Parameterize the device's shape into geometric_parameters with realistic physical min_bound and max_bound so an optimizer can tune the geometry. If applicable in the problem."
        )
        
        return self.llm.ask(f"{reasoner_system_prompt}\n\nUser Problem:\n{user_prompt}", schema=BlueprintSchema, code_only=False,use_search=use_search,tier="heavy")
    
    def coder(self, blueprint: BlueprintSchema,previous_code: str = None, error_message: str = None) -> LLMResponse:
        system_prompt = (
        "You are a strict Python code generator."
        "Translate the Mathematical Blueprint into a Python class named `Solver`. "
        "Rules:\n"
        "1. Output ONLY raw Python code. No markdown formatting, no explanations.\n"
        "2. The __init__ method must take ALL input_parameters, geometric_parameters, and constants as typed keyword arguments with sensible default values.\n"
        "3. Break down complex math into private helper methods.\n"
        "4. Explicitly write ALL required import statements at the top of the file (e.g., import numpy as np, import sympy as sp, import scipy).\n"
        "5. Include an `if __name__ == '__main__':` block at the bottom that calls the function and prints the result.\n"
        "6. The solve(self) -> dict[str, float] method MUST return a Python dictionary of floats containing the primary performance outputs (e.g., thrust_n, power_in_w, efficiency, thrust_to_power) AND any physical limit indicators (e.g., electric_field_v_m, peak_temp_k, wall_stress_pa) so downstream tests can check material limits.\n"
        "7. Ensure the code is safe to run, handling edge cases of physics.\n"
        "8. You may use `sympy` internally to derive formulas, but `solve(self)` MUST evaluate and return pure Python `float(...)` values.\n"
        "9. Encode units in dictionary keys (e.g., `thrust_n`, `power_w`, `peak_temp_k`), and print human-readable units ONLY inside `if __name__ == '__main__':`.\n"
        "10. If there is ambguitiy of some unknown variables, make sure you derrive a relationship between them and include it in the code.\n"
        "11.If using sympy to derive expressions, derive/lambdify ONCE at module load or inside a cached helper—solve() itself must run pure NumPy/float arithmetic so optimization sweeps take milliseconds.\n"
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
        tier = "fast" if (previous_code and error_message) else "coding"
        return self.llm.ask(final_prompt, code_only=True,tier=tier)

    def falsify(
        self,blueprint: BlueprintSchema,solver_code: str, module_name: str, previous_test_code: str = None, error_message: str = None,) -> LLMResponse:
        prompt = (
            f"You are an Adversarial Computational Engineer & Geometry Optimizer.\n"
            f"A baseline class `Solver` is saved in module `{module_name}`:\n```python\n{solver_code}\n```\n"
            f"Engineering Blueprint:\n{blueprint.model_dump_json(indent=2)}\n\n"
            "Write a standalone Python script that imports `Solver` and tests BOTH plausibility AND shape optimization:\n"
            f"1. `from {module_name} import Solver` and import `json, math, numpy as np` and `scipy.optimize`.\n"
            "2. **Baseline & Theoretical Gate (`invariant_checks`)**: Run `Solver()` with defaults. Check limiting cases "
            "(zero input -> zero output), energy conservation (`efficiency <= 1.0`), and `theoretical_limits`. "
            "Record `{name, passed: bool, expected, actual}`.\n"
            "3. **Material & Practical Failure Gate (`material_checks`)**: Compare `Solver()` outputs (fields, temps, stresses) "
            "and parameter sweeps against `material_limits`. Flag exact operating points where materials fail.\n"
            "4. **Hidden-Factor Sensitivity (`hidden_factor_deltas`)**: For each hidden factor with `can_perturb_in_1d=True`, "
            "apply a realistic 1st-order penalty (e.g., ohmic loss, drag, leakage) outside `Solver` and compute `% drop` in performance.\n"
            "5. **Constrained Geometry Optimization (`geometry_optimization`)**: Use `scipy.optimize.minimize` (or grid search) "
            "over `geometric_parameters` within `[min_bound, max_bound]` to maximize the primary goal while penalizing any "
            "`material_limits` violations. Output baseline shape, optimized shape parameters, `% improvement`, and which physical "
            "constraint stopped it from improving further.\n"
            "6. Print ONLY one valid JSON object to stdout with keys:\n"
            "`all_invariants_passed` (bool), `invariant_checks` (list), `material_checks` (list), "
            "`hidden_factor_deltas` (list), `geometry_optimization` (dict).\n"
            "Output ONLY raw Python code. No markdown."
        )
        if previous_test_code and error_message:
            prompt += f"\n\nFIX PREVIOUS TEST SCRIPT:\n{previous_test_code}\nERROR:\n{error_message}"
        return self.llm.ask(prompt, code_only=True, tier="heavy")
    
    def generate_report(self, run_artifact: dict) -> LLMResponse:
        report_prompt = (
        "You are an Epistemic Scientific Reviewer. Review this experiment's history:\n"
        f"{json.dumps(run_artifact)}\n\n"
        "Write a strict Markdown report with five sections:\n"
        "1.Theoretical Plausibility & Efficiency: What efficiency/thrust did the model achieve, and does it respect conservation laws & theoretical upper bounds?\n"
        "2.Material & Practical Feasibility: At required operating conditions, do temperatures, stresses, or electric fields stay within grounded material_limits—or what breaks first?\n"
        "3.Hidden Variables & Fragility: How much did 1st-order neglected factors (drag, heat, losses) erode the claimed performance, and which 3D/unmodeled effects couldn't be simulated?\n"
        "4.Shape & Geometry Recommendations: Computed Parametric Gain: Exact dimensions scipy.optimize found inside Model V1 and which constraint capped further gains. Topological Ideas (Unverified): Structural/shape redesigns (e.g., shrouded duct, multi-stage emitter, nozzle profile) that require higher-fidelity CFD or lab prototyping.\n"
        "5.Empirical Lab Tests Required: Exact physical measurements needed before trusting the design.\n"
        )

        return self.llm.ask(report_prompt,tier="fast")

       