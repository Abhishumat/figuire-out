from pydantic import BaseModel, Field
from typing import List, Optional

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
