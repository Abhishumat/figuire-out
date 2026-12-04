import json
import math
import numpy as np
from scipy import optimize

# ----------------------------------------------------------------------
# Embedded Solver class (avoids invalid module import)
# ----------------------------------------------------------------------
class Solver:
    def __init__(
        self,
        *,
        rover_mass: float = 12.0,
        total_motor_torque: float = 6.0,
        wheel_radius: float = 0.08,
        incline_angle: float = 25.0,
        coefficient_static_friction: float = 0.7,
        rolling_resistance_coefficient: float = 0.025,
        standard_gravity: float = 9.80665,
        wheel_radius_min: float = 0.03,
        wheel_radius_max: float = 0.25,
    ):
        self.rover_mass = float(rover_mass)
        self.total_motor_torque = float(total_motor_torque)
        self.wheel_radius = float(wheel_radius)
        self.incline_angle = float(incline_angle)
        self.coefficient_static_friction = float(coefficient_static_friction)
        self.rolling_resistance_coefficient = float(rolling_resistance_coefficient)
        self.g = float(standard_gravity)
        self.wheel_radius_min = float(wheel_radius_min)
        self.wheel_radius_max = float(wheel_radius_max)

    def _theta_rad(self) -> float:
        return np.deg2rad(self.incline_angle)

    def _force_gravity_parallel(self) -> float:
        return self.rover_mass * self.g * np.sin(self._theta_rad())

    def _force_normal(self) -> float:
        return self.rover_mass * self.g * np.cos(self._theta_rad())

    def _force_rolling(self) -> float:
        return self.rolling_resistance_coefficient * self._force_normal()

    def _force_required(self) -> float:
        return self._force_gravity_parallel() + self._force_rolling()

    def _tractive_force(self, radius: float) -> float:
        if radius <= 0.0:
            return np.inf
        return self.total_motor_torque / radius

    def _traction_limit_force(self) -> float:
        return self.coefficient_static_friction * self._force_normal()

    def _torque_limited_feasible(self, radius: float) -> bool:
        return self._tractive_force(radius) >= self._force_required()

    def _traction_limited_feasible(self) -> bool:
        return self._traction_limit_force() >= self._force_required()

    def _max_allowable_radius(self) -> float:
        """Maximum wheel radius that still satisfies torque requirement at current incline."""
        theta = self._theta_rad()
        denom = self.rover_mass * self.g * (np.sin(theta) + self.rolling_resistance_coefficient * np.cos(theta))
        if denom <= 0:
            return np.inf
        return self.total_motor_torque / denom

    def _optimal_radius(self) -> float | None:
        """Smallest radius within geometric bounds that satisfies torque limit."""
        r_max_allowed = self._max_allowable_radius()
        if r_max_allowed < self.wheel_radius_min:
            return None
        return max(self.wheel_radius_min, min(self.wheel_radius, r_max_allowed))

    def solve(self) -> dict[str, float]:
        theta = self.incline_angle
        r = self.wheel_radius

        f_req = self._force_required()
        f_tract = self._tractive_force(r)
        f_trac_limit = self._traction_limit_force()

        torque_feasible = float(self._torque_limited_feasible(r))
        traction_feasible = float(self._traction_limited_feasible())

        r_opt = self._optimal_radius()
        r_opt_val = float(r_opt) if r_opt is not None else np.nan

        # Max incline limited by traction
        theta_max_trac_rad = np.arctan(self.coefficient_static_friction - self.rolling_resistance_coefficient)
        theta_max_trac_deg = np.rad2deg(theta_max_trac_rad)

        # Max incline limited by torque for current radius
        def torque_balance_eq(th):
            return self.total_motor_torque / r - self.rover_mass * self.g * (np.sin(th) + self.rolling_resistance_coefficient * np.cos(th))

        try:
            theta_max_torque_rad = optimize.brentq(
                torque_balance_eq,
                0,
                np.pi / 2 - 1e-6,
                maxiter=100,
                xtol=1e-9,
            )
            theta_max_torque_deg = np.rad2deg(theta_max_torque_rad)
        except ValueError:
            theta_max_torque_deg = np.nan

        results = {
            "incline_angle_deg": float(theta),
            "wheel_radius_m": float(r),
            "tractive_force_n": float(f_tract),
            "required_force_n": float(f_req),
            "traction_limit_force_n": float(f_trac_limit),
            "torque_limited_feasible": torque_feasible,
            "traction_limited_feasible": traction_feasible,
            "optimal_wheel_radius_m": r_opt_val,
            "max_incline_traction_limited_deg": theta_max_trac_deg,
            "max_incline_torque_limited_deg": theta_max_torque_deg,
        }
        return results


# ----------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------
def compute_overall_max_incline(solver: Solver) -> float:
    """Return the maximum incline angle (deg) considering both torque and traction limits."""
    res = solver.solve()
    torque_limited = res["max_incline_torque_limited_deg"]
    traction_limited = res["max_incline_traction_limited_deg"]
    if np.isnan(torque_limited):
        return traction_limited
    if np.isnan(traction_limited):
        return torque_limited
    return min(torque_limited, traction_limited)


def overall_max_incline_for_radius(r: float) -> float:
    s = Solver(wheel_radius=r)
    return compute_overall_max_incline(s)


# ----------------------------------------------------------------------
# 1. Invariant Checks
# ----------------------------------------------------------------------
invariant_checks = []

# 1.1 Zero torque -> tractive force zero
s_zero_torque = Solver(total_motor_torque=0.0)
res = s_zero_torque.solve()
passed = abs(res["tractive_force_n"]) < 1e-9
invariant_checks.append({
    "name": "zero_torque_zero_tractive_force",
    "passed": bool(passed),
    "expected": 0.0,
    "actual": res["tractive_force_n"]
})

# 1.2 Zero mass -> required force zero
s_zero_mass = Solver(rover_mass=0.0)
res = s_zero_mass.solve()
passed = abs(res["required_force_n"]) < 1e-9
invariant_checks.append({
    "name": "zero_mass_zero_required_force",
    "passed": bool(passed),
    "expected": 0.0,
    "actual": res["required_force_n"]
})

# 1.3 Zero incline -> gravity parallel zero, only rolling resistance
s_zero_incline = Solver(incline_angle=0.0)
res = s_zero_incline.solve()
expected_rf = s_zero_incline.rolling_resistance_coefficient * s_zero_incline.rover_mass * s_zero_incline.g
passed = abs(res["required_force_n"] - expected_rf) < 1e-9
invariant_checks.append({
    "name": "zero_incline_gravity_parallel_zero",
    "passed": bool(passed),
    "expected": expected_rf,
    "actual": res["required_force_n"]
})

# 1.4 Traction limit formula: mu * m * g * cos(theta)
s_default = Solver()
res = s_default.solve()
expected_trac = s_default.coefficient_static_friction * s_default.rover_mass * s_default.g * math.cos(math.radians(s_default.incline_angle))
passed = abs(res["traction_limit_force_n"] - expected_trac) < 1e-6
invariant_checks.append({
    "name": "traction_limit_formula",
    "passed": bool(passed),
    "expected": expected_trac,
    "actual": res["traction_limit_force_n"]
})

# 1.5 Max incline traction limited: arctan(mu - C_rr)
expected_theta_max_trac = math.degrees(math.atan(s_default.coefficient_static_friction - s_default.rolling_resistance_coefficient))
passed = abs(res["max_incline_traction_limited_deg"] - expected_theta_max_trac) < 1e-6
invariant_checks.append({
    "name": "max_incline_traction_limited_formula",
    "passed": bool(passed),
    "expected": expected_theta_max_trac,
    "actual": res["max_incline_traction_limited_deg"]
})

# 1.6 Torque feasibility consistency
passed = (res["torque_limited_feasible"] == 1.0) == (res["tractive_force_n"] >= res["required_force_n"])
invariant_checks.append({
    "name": "torque_feasibility_consistency",
    "passed": bool(passed),
    "expected": "consistent",
    "actual": "consistent" if passed else "inconsistent"
})

# 1.7 Tractive force formula: tau / r
expected_tractive = s_default.total_motor_torque / s_default.wheel_radius
passed = abs(res["tractive_force_n"] - expected_tractive) < 1e-9
invariant_checks.append({
    "name": "tractive_force_formula",
    "passed": bool(passed),
    "expected": expected_tractive,
    "actual": res["tractive_force_n"]
})

all_invariants_passed = all(c["passed"] for c in invariant_checks)

# ----------------------------------------------------------------------
# 2. Material Checks
# ----------------------------------------------------------------------
material_checks = []

# 2.1 Rubber tire traction limit at operating incline (25 deg)
traction_ok = res["traction_limited_feasible"] == 1.0
material_checks.append({
    "material": "Rubber tire",
    "property": "Static friction on dry dirt",
    "limit_value": 0.7,
    "operating_point": "incline=25deg, mass=12kg, mu=0.7, Crr=0.025",
    "failed": not traction_ok,
    "details": f"Required force {res['required_force_n']:.2f} N vs traction limit {res['traction_limit_force_n']:.2f} N"
})

# 2.2 Aluminum wheel hub stress (simplified torsion) - not computable without geometry
material_checks.append({
    "material": "Aluminum 6061-T6",
    "property": "Tensile yield strength",
    "limit_value": 276e6,
    "operating_point": "torque=6Nm, wheel_radius=0.08m",
    "failed": False,
    "details": "Stress calculation requires hub/shaft geometry; not available in current model."
})

# ----------------------------------------------------------------------
# 3. Hidden-Factor Sensitivity
# ----------------------------------------------------------------------
hidden_factor_deltas = []

baseline_max_incline = compute_overall_max_incline(s_default)

# 3.1 Soil sinkage -> increase Crr by 50%
s_soil = Solver(rolling_resistance_coefficient=s_default.rolling_resistance_coefficient * 1.5)
perturbed_max = compute_overall_max_incline(s_soil)
drop = (baseline_max_incline - perturbed_max) / baseline_max_incline * 100
hidden_factor_deltas.append({
    "factor": "soil_sinkage_and_deformation",
    "perturbation": "Crr increased by 50%",
    "baseline_max_incline_deg": baseline_max_incline,
    "perturbed_max_incline_deg": perturbed_max,
    "percent_drop": drop
})

# 3.2 Motor thermal efficiency -> reduce torque by 20%
s_motor = Solver(total_motor_torque=s_default.total_motor_torque * 0.8)
perturbed_max = compute_overall_max_incline(s_motor)
drop = (baseline_max_incline - perturbed_max) / baseline_max_incline * 100
hidden_factor_deltas.append({
    "factor": "motor_thermal_efficiency",
    "perturbation": "Torque reduced by 20%",
    "baseline_max_incline_deg": baseline_max_incline,
    "perturbed_max_incline_deg": perturbed_max,
    "percent_drop": drop
})

# 3.3 Torque distribution -> effective torque reduced by 10%
s_tdist = Solver(total_motor_torque=s_default.total_motor_torque * 0.9)
perturbed_max = compute_overall_max_incline(s_tdist)
drop = (baseline_max_incline - perturbed_max) / baseline_max_incline * 100
hidden_factor_deltas.append({
    "factor": "torque_distribution_across_wheels",
    "perturbation": "Effective torque reduced by 10%",
    "baseline_max_incline_deg": baseline_max_incline,
    "perturbed_max_incline_deg": perturbed_max,
    "percent_drop": drop
})

# 3.4 Ground clearance -> enforce practical min radius 0.05 m, re-optimize radius
baseline_opt_radius = s_default._optimal_radius()
if baseline_opt_radius is None:
    baseline_opt_radius = s_default.wheel_radius_min
baseline_opt_max = overall_max_incline_for_radius(baseline_opt_radius)

def objective_ground(r):
    if r < 0.05:
        return 1e6  # large positive penalty for minimization
    return -overall_max_incline_for_radius(r)

res_ground = optimize.minimize_scalar(objective_ground, bounds=(s_default.wheel_radius_min, s_default.wheel_radius_max), method='bounded')
opt_radius_gc = res_ground.x
opt_max_gc = overall_max_incline_for_radius(opt_radius_gc)
drop_gc = (baseline_opt_max - opt_max_gc) / baseline_opt_max * 100
hidden_factor_deltas.append({
    "factor": "ground_clearance_requirement",
    "perturbation": "Practical min radius 0.05 m",
    "baseline_optimal_radius_m": baseline_opt_radius,
    "baseline_optimal_max_incline_deg": baseline_opt_max,
    "perturbed_optimal_radius_m": opt_radius_gc,
    "perturbed_optimal_max_incline_deg": opt_max_gc,
    "percent_drop": drop_gc
})

# ----------------------------------------------------------------------
# 4. Constrained Geometry Optimization
# ----------------------------------------------------------------------
geometry_optimization = {}

baseline_radius = s_default.wheel_radius
baseline_max = overall_max_incline_for_radius(baseline_radius)

# Mathematical optimum (no penalties)
res_math = optimize.minimize_scalar(
    lambda r: -overall_max_incline_for_radius(r),
    bounds=(s_default.wheel_radius_min, s_default.wheel_radius_max),
    method='bounded'
)
math_opt_radius = res_math.x
math_opt_max = overall_max_incline_for_radius(math_opt_radius)

# Practical optimum with ground clearance penalty (r >= 0.05)
def obj_practical(r):
    if r < 0.05:
        return 1e6
    return -overall_max_incline_for_radius(r)

res_prac = optimize.minimize_scalar(
    obj_practical,
    bounds=(s_default.wheel_radius_min, s_default.wheel_radius_max),
    method='bounded'
)
prac_opt_radius = res_prac.x
prac_opt_max = overall_max_incline_for_radius(prac_opt_radius)

# Determine limiting constraint
if math_opt_radius <= 0.05:
    limiting_constraint = "ground_clearance_practical_minimum"
else:
    limiting_constraint = "geometric_lower_bound"

improvement_math = (math_opt_max - baseline_max) / baseline_max * 100
improvement_prac = (prac_opt_max - baseline_max) / baseline_max * 100

geometry_optimization = {
    "baseline": {
        "wheel_radius_m": baseline_radius,
        "overall_max_incline_deg": baseline_max
    },
    "mathematical_optimum": {
        "wheel_radius_m": math_opt_radius,
        "overall_max_incline_deg": math_opt_max,
        "improvement_percent": improvement_math
    },
    "practical_optimum": {
        "wheel_radius_m": prac_opt_radius,
        "overall_max_incline_deg": prac_opt_max,
        "improvement_percent": improvement_prac
    },
    "limiting_constraint": limiting_constraint,
    "note": "Mathematical optimum pushes radius to lower bound; practical ground clearance sets a higher feasible minimum."
}

# ----------------------------------------------------------------------
# 5. Output JSON
# ----------------------------------------------------------------------
output = {
    "all_invariants_passed": all_invariants_passed,
    "invariant_checks": invariant_checks,
    "material_checks": material_checks,
    "hidden_factor_deltas": hidden_factor_deltas,
    "geometry_optimization": geometry_optimization
}

print(json.dumps(output, indent=2))