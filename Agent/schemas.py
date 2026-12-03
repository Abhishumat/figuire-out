# schemas.py
from pydantic import BaseModel
from typing import List, Optional

class Parameter(BaseModel):
    name: str
    type: str
    unit: Optional[str]
    description: str

class Constant(BaseModel):
    name: str
    value: float
    unit: str
    description: str

class GeometricParameter(BaseModel):
    name: str
    default_value: float
    min_bound: float
    max_bound: float
    unit: str
    description: str  # e.g. "Collector shroud half-angle or throat radius"

class MaterialLimit(BaseModel):
    material_name: str      # e.g. "Tungsten", "6061-T6 Aluminum", "Air (STP)"
    property_name: str      # e.g. "dielectric_breakdown", "melting_point", "yield_strength"
    limit_value: float
    unit: str
    failure_mode: str       # e.g. "Corona turns into destructive arc above 3e6 V/m"

class HiddenFactor(BaseModel):
    name: str               # e.g. "Quadratic aerodynamic drag", "3D plasma instability"
    can_perturb_in_1d: bool # True = Falsifier can test 1st-order effect; False = Needs CFD/Lab
    expected_effect: str

class BlueprintSchema(BaseModel):
    is_valid_physics_problem: bool
    goal: str
    methodology: str
    core_formulas: List[str]
    theoretical_limits: List[str]           # e.g. "Thrust/Power <= 2/v_exhaust; Efficiency <= 1.0"

    input_parameters: List[Parameter]
    constants: List[Constant]
    geometric_parameters: List[GeometricParameter]
    material_limits: List[MaterialLimit]
    hidden_factors: List[HiddenFactor]

    required_libraries: List[str]
    constraints_and_edge_cases: List[str]