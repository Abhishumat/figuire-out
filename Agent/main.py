# main.py
import json
import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler
from Agent.schemas import BlueprintSchema

from Agent.agent import ResearchAgent
from Agent.llm import LLMResponse,LLMRouter
from Agent.sandbox import Sandbox


class Orchestrator:
    """Ties the Reasoner, Coder, Sandbox, Falsifier, and Reviewer together."""

    def __init__(self, model_name: str | None = None, config: dict | None = None):
        cfg = config or {}
        self.cfg = {
            "sandbox_timeout": cfg.get("sandbox_timeout", 25),
            "sandbox_memory_mb": cfg.get("sandbox_memory_mb", 512),
            "sandbox_keep_files": cfg.get("sandbox_keep_files", 20),
            "max_coder_attempts": cfg.get("max_coder_attempts", 3),
            "max_falsifier_attempts": cfg.get("max_falsifier_attempts", 3),
            "enable_falsifier": cfg.get("enable_falsifier", True),
            "enable_repair_gate": cfg.get("enable_repair_gate", True),
            "use_search": cfg.get("use_search", True),
        }
        self.agent = ResearchAgent(model_name)
        if tier_overrides := cfg.get("tier_overrides"):
            self.agent.llm.tier_config.update({
                t: {**self.agent.llm.tier_config.get(t, {}), **v}
                for t, v in tier_overrides.items()
            })
        self.sandbox = Sandbox(
            timeout=self.cfg["sandbox_timeout"],
            max_memory_mb=self.cfg["sandbox_memory_mb"],
        )
        os.makedirs("Logs", exist_ok=True)
        self.logger = logging.getLogger("FigureOutLogger")
        if not self.logger.handlers:
            self.logger.setLevel(logging.DEBUG)
            file_handler = RotatingFileHandler("Logs/app.log", maxBytes=5 * 1024 * 1024, backupCount=5)
            file_handler.setLevel(logging.DEBUG)
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)

    def _save_checkpoint(self, run_artifact: dict) -> None:
        os.makedirs("History", exist_ok=True)
        with open(run_artifact["history_file"], "w", encoding="utf-8") as f:
            json.dump(run_artifact, f, indent=4)

    def _record_trace(self, run_artifact: dict, step_name: str, res: LLMResponse) -> None:
        run_artifact["model_trace"].append({
            "step": step_name,
            "model_used": res.model_used,
            "key_used": res.key_used,
            "latency_ms": res.latency_ms,
            "tokens": {"in": res.input_tokens, "out": res.output_tokens, "total": res.total_tokens},
            "rate_limit_remaining": res.rate_limit_remaining,
            "fallback_triggered": res.fallback_triggered,
            "failed_attempts": res.failed_attempts,
            "grounding_sources": res.sources,
        })

    def _run_coder_loop(
        self,
        blueprint,
        run_artifact: dict,
        initial_code: str | None = None,
        initial_error: str | None = None,
        max_attempts: int = 3,
        step_prefix: str = "coder",) -> dict | None:
        """Generates, syntax-checks, and executes Solver code with self-repair."""
        current_code = initial_code
        current_error = initial_error

        for attempt in range(1, max_attempts + 1):
            self.logger.info(f"2. Code Generation ({step_prefix} attempt {attempt}/{max_attempts})...")
            coder_res = self.agent.coder(blueprint, current_code, current_error)
            self._record_trace(run_artifact, f"{step_prefix}_attempt_{attempt}", coder_res)
            current_code = coder_res.data
            run_artifact["code"] = current_code

            syntax = self.sandbox.check_syntax(current_code)
            if not syntax["valid"]:
                self.logger.warning(f"Syntax Error caught by Linter: {syntax['error']}")
                current_error = f"SyntaxError: {syntax['error']}"
                continue

            self.logger.info("3. Executing Solver in Sandbox...")
            result = self.sandbox.execute(current_code, prefix="physics_model",run_id=run_artifact["timestamp"])
            run_artifact["execution_success"] = result["success"]
            run_artifact["output"] = result["output"]

            if result["success"]:
                self.logger.info(f"Solver Executed! Output: {result['output']}")
                return result

            self.logger.warning(f"Solver Runtime Error: {result['output']}")
            current_error = result["output"]

        return None

    def _run_falsifier_loop(
        self,
        blueprint,
        solver_code: str,
        module_name: str,
        run_artifact: dict,
        max_attempts: int = 3,
    ) -> dict | None:
        """Generates and runs adversarial tests + geometry optimization against Solver."""
        test_code = None
        test_error = None

        for attempt in range(1, max_attempts + 1):
            self.logger.info(f"4. Running Falsifier & Shape Optimizer (attempt {attempt}/{max_attempts})...")
            falsify_res = self.agent.falsify(blueprint, solver_code, module_name, test_code, test_error)
            self._record_trace(run_artifact, f"falsifier_attempt_{attempt}", falsify_res)
            test_code = falsify_res.data
            run_artifact["falsification_code"] = test_code

            syntax = self.sandbox.check_syntax(test_code,extra_allowed_modules={module_name})
            if not syntax["valid"]:
                self.logger.warning(f"Falsifier Syntax Error: {syntax['error']}")
                test_error = f"SyntaxError: {syntax['error']}"
                continue

            result = self.sandbox.execute(test_code, prefix="falsify",run_id=run_artifact["timestamp"])
            if not result["success"]:
                self.logger.warning(f"Falsifier Runtime Error: {result['output']}")
                test_error = result["output"]
                continue

            # Validate that Falsifier printed pure JSON (if not, self-repair!)
            try:
                raw_out = result["output"].strip()
                raw_out = LLMRouter._clean(raw_out)
                parsed = json.loads(raw_out)
                run_artifact["falsification_data"] = parsed
                self.logger.info("Falsification & Shape Optimization complete!")
                return parsed
            except json.JSONDecodeError as je:
                self.logger.warning(f"Falsifier output was not valid JSON: {je}")
                test_error = f"Your script must print ONLY valid JSON to stdout. Got:\n{result['output'][:500]}"

        self.logger.warning("Falsifier failed to produce valid JSON; continuing to report with baseline only.")
        return None

    def solve(self, prompt: str = "", resume_file: str | None = None) -> dict:
        if resume_file and os.path.exists(resume_file):
            with open(resume_file, "r", encoding="utf-8") as f:
                run_artifact = json.load(f)
            prompt = run_artifact["prompt"]
            run_artifact.setdefault("completed_stages", [])
            self.logger.info(f"Resuming {resume_file} (completed: {run_artifact['completed_stages']})")
        else:
            run_timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            run_artifact = {
                "timestamp": run_timestamp,
                "history_file": os.path.join("History", f"result_history_{run_timestamp}.json"),
                "prompt": prompt,
                "completed_stages": [],
                "blueprint": None,
                "code": None,
                "solver_module": None,
                "execution_success": False,
                "output": None,
                "falsification_code": None,
                "falsification_data": None,
                "report": None,
                "model_trace": [],
                "stage_failed_at": None,
            }

        completed = set(run_artifact["completed_stages"])

        try:
            # --- STAGE 1: REASONING ---
            if "reasoning" not in completed:
                self.logger.info("1. Reasoning (with Web Search)...")
                run_artifact["stage_failed_at"] = "Reasoning"
                reason_res = self.agent.reason(prompt, use_search=self.cfg["use_search"])
                self._record_trace(run_artifact, "reasoning", reason_res)
                blueprint = reason_res.data
                run_artifact["blueprint"] = blueprint.model_dump()
                run_artifact["completed_stages"].append("reasoning")
                self._save_checkpoint(run_artifact)
            else:
                self.logger.info("1. Reasoning [Restored from checkpoint]")
                blueprint = BlueprintSchema.model_validate(run_artifact["blueprint"])

            if not blueprint.is_valid_physics_problem:
                run_artifact["output"] = "Agent determined this is not a valid physics problem."
                run_artifact["stage_failed_at"] = "Invalid Problem"
                return run_artifact

            # --- STAGE 2 & 3: SOLVER ---
            if "solver" not in completed:
                run_artifact["stage_failed_at"] = "Solver Generation / Execution"
                solver_result = self._run_coder_loop(blueprint, run_artifact,max_attempts=self.cfg["max_coder_attempts"], step_prefix="coder")
                if not solver_result:
                    self.logger.error("Agent failed to build working Solver after several attempts.")
                    return run_artifact
                run_artifact["solver_module"] = solver_result["module_name"]
                run_artifact["completed_stages"].append("solver")
                self._save_checkpoint(run_artifact)
            else:
                self.logger.info("2-3. Solver [Restored from checkpoint]")
                module_name = run_artifact["solver_module"]
                os.makedirs("Sandbox", exist_ok=True)
                restored_path = os.path.join("Sandbox", f"{module_name}.py")
                if not os.path.exists(restored_path) and run_artifact.get("code"):
                    with open(restored_path, "w", encoding="utf-8") as f:
                        f.write(run_artifact["code"])
                solver_result = {"module_name": module_name, "success": True}

            # --- STAGE 4: FALSIFICATION ---
            if "falsification" not in completed and self.cfg["enable_falsifier"]:
                run_artifact["stage_failed_at"] = "Falsification"
                falsify_data = self._run_falsifier_loop(
                    blueprint,
                    run_artifact["code"],
                    solver_result["module_name"],
                    run_artifact,
                    max_attempts=self.cfg["max_falsifier_attempts"],
                )
                if falsify_data and self.cfg["enable_repair_gate"] and not falsify_data.get("all_invariants_passed", True):
                    failed_checks = [c for c in falsify_data.get("invariant_checks", []) if not c.get("passed")]
                    self.logger.warning(f"Physics invariants failed: {failed_checks}. Sending back to Coder...")
                    repair_error = f"FAILED physical invariant checks:\n{json.dumps(failed_checks, indent=2)}"
                    repaired_result = self._run_coder_loop(
                        blueprint, run_artifact,
                        initial_code=run_artifact["code"], initial_error=repair_error,
                        max_attempts=self.cfg["max_coder_attempts"], step_prefix="coder_repair",
                    )
                    if repaired_result:
                        run_artifact["solver_module"] = repaired_result["module_name"]
                        run_artifact["falsification_data"] = None  
                        self._run_falsifier_loop(
                            blueprint, run_artifact["code"], repaired_result["module_name"], run_artifact, max_attempts=self.cfg["max_falsifier_attempts"]
                        )
                run_artifact["completed_stages"].append("falsification")
                self._save_checkpoint(run_artifact)
            elif not self.cfg["enable_falsifier"]:
                self.logger.info("4. Falsification skipped (disabled in settings).")
            else:
                self.logger.info("4. Falsification [Restored from checkpoint]")

            # --- STAGE 5: REPORT ---
            if "report" not in completed:
                self.logger.info("5. Generating Final Epistemic Report...")
                run_artifact["stage_failed_at"] = "Report Generation"
                report_payload = {
                    "prompt": run_artifact.get("prompt"),
                    "blueprint": run_artifact.get("blueprint"),
                    "baseline_output": run_artifact.get("output"),
                    "falsification_data": run_artifact.get("falsification_data"),
                    "sources": [
                        url
                        for step in run_artifact.get("model_trace", [])
                        for url in step.get("grounding_sources", [])
                    ],
                }
                report_res = self.agent.generate_report(report_payload)
                self._record_trace(run_artifact, "final_report", report_res)
                run_artifact["report"] = report_res.data
                run_artifact["completed_stages"].append("report")

            run_artifact["stage_failed_at"] = None
            return run_artifact

        except Exception as e:
            run_artifact["execution_success"] = False
            run_artifact["output"] = f"System Error: {str(e)}"
            self.logger.exception(f"Unexpected error: {e}")
            return run_artifact

        finally:
            self._save_checkpoint(run_artifact)
# if __name__ == "__main__":
#     orchestrator = Orchestrator()  # None = uses default fallback chain!
#     user_prompt = "At what wind speed does a 30-degree launch angle stop being optimal?"
#     result = orchestrator.solve(user_prompt)
#     print("\n================ FINAL REPORT ================\n")
#     print(result.get("report") or result.get("output"))