import os

#Logging
from datetime import datetime
import logging
from logging.handlers import RotatingFileHandler

#Agent Imports
import json
from Agent.llm import LLMResponse
from Agent.agent import Research_agent
from Agent.sandbox import Sandbox

class Orchestrator:
    """Ties the agent and sandbox together.
       Includes logging and error handling."""
    
    def __init__(self, model_name: str | None = None):
        self.agent = Research_agent(model_name)
        self.sandbox = Sandbox()

        # --------Set up logging--------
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

    def _record_trace(self, run_artifact: dict, step_name: str, res: LLMResponse):
        run_artifact["model_trace"].append({
            "step": step_name,
            "model_used": res.model_used,
            "fallback_triggered": res.fallback_triggered,
            "failed_attempts": res.failed_attempts,
            "grounding_sources": res.sources,
        })

    def solve(self, prompt: str):
        current_code = None
        current_error = None
        result = None
        run_timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        run_artifact = {
            "timestamp": run_timestamp,
            "prompt": prompt,
            "blueprint": None,
            "code": None,
            "execution_success": False,
            "output": None,
            "report": None,
            "model_trace": [],
            "stage_failed_at": None
        }
        
        try:
        #-----------------------------------------------------------------------------------------------
        # 1. Reasoning Stage

            self.logger.info("1. Reasoning...")
            run_artifact["stage_failed_at"] = "Reasoning"

            reason_res = self.agent.reason(prompt)

            self._record_trace(run_artifact, "reasoning", reason_res)
            blueprint = reason_res.data 
            run_artifact["blueprint"] = blueprint.model_dump()

            if not blueprint.is_valid_physics_problem:
                run_artifact["output"] = "Agent determined this is not a valid physics problem."
                run_artifact["stage_failed_at"] = "Invalid Problem"
                return run_artifact

        #-----------------------------------------------------------------------------------------------
        # 2. Code Generation Loop (up to 3 attempts)

            self.logger.info("2. Generating Code Class...")
            run_artifact["stage_failed_at"] = "Code Generation"
            attempt,max_attempts = 1,3

            while attempt <= max_attempts:
                
                    self.logger.info(f"Attempt : {attempt}/{max_attempts}")
                    
                    # 2.1 Generate code (passes None on the first loop, passes errors on subsequent loops)

                    coder_res = self.agent.coder(blueprint, current_code, current_error)
                    self._record_trace(run_artifact, f"coder_attempt_{attempt}", coder_res)
                    current_code = coder_res.data
                    run_artifact["code"] = current_code

                    #-----------------------------------------------------------------------------------
                    # 2.2 Fast Linter Check

                    syntax_check = self.sandbox.check_syntax(current_code)
                    if not syntax_check["valid"]:
                        self.logger.warning(f"Syntax Error caught by Linter: {syntax_check['error']}")
                        current_error = f"SyntaxError: {syntax_check['error']}"
                        attempt += 1
                        continue 

        #-----------------------------------------------------------------------------------------------
        # 3. Sandbox Execution (If syntax is valid)

                    self.logger.info("3. Executing in Sandbox...")
                    run_artifact["stage_failed_at"] = "Sandbox Execution"

                    result = self.sandbox.execute(current_code, str(blueprint))

                    run_artifact["execution_success"] = result["success"]
                    run_artifact["output"] = result["output"]
                    
                    if result["success"]:
                        run_artifact["stage_failed_at"] = None
                        self.logger.info("Execution Successful!")
                        self.logger.info(f"Output: {result['output']}")
                        break
                    else:
                        self.logger.warning(f"Runtime Error: {result['output']}")
                        current_error = result['output']
                        attempt += 1

                    #-----------------------------------------------------------------------------------

            # Check if it failed all 3 attempts
            if attempt > max_attempts:
                self.logger.error("Agent failed to write working code after 3 attempts.")
                return run_artifact # finally would still run if we return here.

        #-----------------------------------------------------------------------------------------------
        #4. Generate Report
            self.logger.info("4. Generating Report...")
            run_artifact["stage_failed_at"] = "Report Generation"

            report_res = self.agent.generate_report(run_artifact)
            self._record_trace(run_artifact, "final_report", report_res)

            run_artifact["report"] = report_res.data
            run_artifact["stage_failed_at"] = None
            return run_artifact

        #-----------------------------------------------------------------------------------------------

        except Exception as e:
            run_artifact["execution_success"] = False
            run_artifact["output"] = f"System Error: {str(e)}"
            self.logger.exception(f"Unexpected error: {e}")
            return run_artifact

        finally:
            if current_code:
                self.logger.debug(f"Generated Code:\n{current_code}")
            if result:
                self.logger.debug(f"Raw Execution Result: {result}")
            
            os.makedirs("History", exist_ok=True)
            log_file = os.path.join("History", f"result_history_{run_timestamp}.json")
            with open(log_file, "w") as f:
                json.dump(run_artifact, f, indent=4)

    
if __name__ == "__main__":

    orchestrator = Orchestrator()
    user_prompt = "At what wind speed does a 30-degree launch angle stop being optimal?"
    
    output = orchestrator.solve(user_prompt)
    if output["execution_success"]:
        print("\n================ FINAL REPORT ================\n")
        print(output["report"])
    else:
        print("\n================ ERROR REPORT ================\n")
        print(f"Stage Failed At: {output['stage_failed_at']}")
        print(f"Error/Output: {output['output']}")

    