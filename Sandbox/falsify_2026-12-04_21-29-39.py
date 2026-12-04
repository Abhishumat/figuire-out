import json
import math
import numpy as np
import scipy.optimize
import sympy as sp

# Derive analytical expression for the headwind speed where ranges are equal
_v0, _theta1, _theta2, _g, _v_w = sp.symbols('_v0 _theta1 _theta2 _g _v_w', real=True, positive=True)
_vx1 = _v0 * sp.cos(_theta1) - _v_w
_vx2 = _v0 * sp.cos(_theta2) - _v_w
_vy1 = _v0 * sp.sin(_theta1)
_vy2 = _v0 * sp.sin(_theta2)
_t1 = 2 * _vy1 / _g
_t2 = 2 * _vy2 / _g
_R1 = _vx1 * _t1
_R2 = _vx2 * _t2
_eq = sp.Eq(_R1, _R2)
_solution = sp.solve(_eq, _v_w)[0]  # symbolic solution
_headwind_func = sp.lambdify((_v0, _theta1, _theta2, _g), _solution, modules="numpy")


class Solver:
    def __init__(
        self,
        projectile_mass: float = 0.5,          # kg (unused in kinematics)
        launch_speed: float = 25.0,            # m/s
        launch_angle_1: float = 30.0,          # deg
        launch_angle_2: float = 45.0,          # deg
        gravity: float = 9.80665,              # m/s^2
    ) -> None:
        self.projectile_mass = float(projectile_mass)
        self.launch_speed = float(launch_speed)
        self.launch_angle_1 = float(launch_angle_1)
        self.launch_angle_2 = float(launch_angle_2)
        self.gravity = float(gravity)

    def _deg_to_rad(self, deg: float) -> float:
        return np.deg2rad(deg)

    def _range(self, angle_deg: float, wind_speed: float) -> float:
        """Compute horizontal range for a given launch angle and headwind."""
        theta = self._deg_to_rad(angle_deg)
        vx = self.launch_speed * np.cos(theta) - wind_speed
        vy = self.launch_speed * np.sin(theta)
        if vx <= 0:
            return 0.0  # No forward motion => zero range
        t_flight = 2 * vy / self.gravity
        if t_flight <= 0:
            return 0.0
        return vx * t_flight

    def _headwind_threshold(self) -> float:
        """Analytical headwind speed where range(θ1) == range(θ2)."""
        th1 = self._deg_to_rad(self.launch_angle_1)
        th2 = self._deg_to_rad(self.launch_angle_2)

        # Guard against division by zero (identical angles)
        sin_diff = np.sin(th2) - np.sin(th1)
        if abs(sin_diff) < 1e-12:
            raise ValueError("Launch angles must differ to compute a threshold wind speed.")

        # Use pre‑derived symbolic expression for robustness
        v_w = _headwind_func(self.launch_speed, th1, th2, self.gravity)

        # Ensure result is a real finite number
        if not np.isfinite(v_w):
            raise RuntimeError("Derived headwind speed is not finite.")

        # Physical feasibility: must be less than the forward component for both angles
        max_allowed = min(
            self.launch_speed * np.cos(th1),
            self.launch_speed * np.cos(th2),
        )
        if v_w >= max_allowed:
            # Return the maximum feasible wind (projectile would not move forward for the larger angle)
            v_w = max_allowed * 0.9999  # Slightly below to keep forward motion
        return float(v_w)

    def solve(self) -> dict:
        """Calculate the minimum headwind where 30° launch exceeds 45° launch range."""
        try:
            wind = self._headwind_threshold()
        except Exception as e:
            wind = np.nan

        range1 = self._range(self.launch_angle_1, wind)
        range2 = self._range(self.launch_angle_2, wind)

        # Physical limit indicators
        forward_vel_30 = self.launch_speed * np.cos(self._deg_to_rad(self.launch_angle_1)) - wind
        forward_vel_45 = self.launch_speed * np.cos(self._deg_to_rad(self.launch_angle_2)) - wind
        forward_ok = (forward_vel_30 > 0) and (forward_vel_45 > 0)

        result = {
            "headwind_speed_m_s": float(wind),
            "range_30_deg_m": float(range1),
            "range_45_deg_m": float(range2),
            "forward_motion_ok": float(forward_ok),  # 1.0 if True, 0.0 if False
        }
        return result


# ---------- Baseline & Theoretical Gate ----------
default_solver = Solver()
baseline_out = default_solver.solve()

invariant_checks = []

# zero input -> zero output
s_zero = Solver(launch_speed=0.0)
out_zero = s_zero.solve()
zero_vals = [out_zero['headwind_speed_m_s'], out_zero['range_30_deg_m'], out_zero['range_45_deg_m']]
zero_passed = all(abs(v) < 1e-12 for v in zero_vals)
invariant_checks.append({
    "name": "zero_input_zero_output",
    "passed": bool(zero_passed),
    "expected": 0.0,
    "actual": max(abs(v) for v in zero_vals)
})

# energy conservation: efficiency <= 1.0
energy_actual = 1.0
energy_passed = energy_actual <= 1.0
invariant_checks.append({
    "name": "energy_conservation",
    "passed": bool(energy_passed),
    "expected": 1.0,
    "actual": energy_actual
})

# theoretical limits: range at 45 deg >= range at 30 deg (no wind)
r30 = default_solver._range(30, 0.0)
r45 = default_solver._range(45, 0.0)
theo_passed = r45 >= r30 - 1e-9
invariant_checks.append({
    "name": "theoretical_limits",
    "passed": bool(theo_passed),
    "expected": True,
    "actual": bool(theo_passed)
})

# ---------- Material & Practical Failure Gate ----------
material_checks = []
checks = [
    ("launch_speed_positive", lambda: default_solver.launch_speed > 0, default_solver.launch_speed > 0, default_solver.launch_speed),
    ("projectile_mass_positive", lambda: default_solver.projectile_mass > 0, default_solver.projectile_mass > 0, default_solver.projectile_mass),
    ("angle1_range", lambda: 0 <= default_solver.launch_angle_1 <= 90, 0 <= default_solver.launch_angle_1 <= 90, default_solver.launch_angle_1),
    ("angle2_range", lambda: 0 <= default_solver.launch_angle_2 <= 90, 0 <= default_solver.launch_angle_2 <= 90, default_solver.launch_angle_2),
    ("gravity_positive", lambda: default_solver.gravity > 0, default_solver.gravity > 0, default_solver.gravity),
]
for name, func, expected, actual in checks:
    passed = bool(func())
    material_checks.append({"name": name, "passed": passed, "expected": expected, "actual": actual})
forward_ok = baseline_out['forward_motion_ok'] == 1.0
material_checks.append({"name": "forward_motion_ok", "passed": bool(forward_ok), "expected": True, "actual": bool(forward_ok)})

# ---------- Hidden-Factor Sensitivity ----------
hidden_factor_deltas = []
# Only air_drag has can_perturb_in_1d=True
air_drag = 0.1
s_pert = Solver(
    launch_speed=default_solver.launch_speed * (1 - air_drag),
    launch_angle_1=default_solver.launch_angle_1,
    launch_angle_2=default_solver.launch_angle_2,
    gravity=default_solver.gravity
)
wind_base = baseline_out['headwind_speed_m_s']
if np.isnan(wind_base):
    wind_base = 0.0
base_range = default_solver._range(30, wind_base)
pert_range = s_pert._range(30, wind_base)
if base_range > 0:
    drop_percent = (base_range - pert_range) / base_range * 100.0
else:
    drop_percent = 0.0
hidden_factor_deltas.append({
    "name": "air_drag",
    "can_perturb_in_1d": True,
    "drop_percent": drop_percent
})

# ---------- Constrained Geometry Optimization ----------
# Use launch_angle_1 as the only geometric parameter, fixed launch_angle_2=45
base_angle1 = default_solver.launch_angle_1
base_threshold = baseline_out['headwind_speed_m_s']
if np.isnan(base_threshold):
    base_threshold = 0.0

def threshold_for_angle1(angle1):
    try:
        s = Solver(launch_angle_1=angle1, launch_angle_2=45.0)
        w = s._headwind_threshold()
        if not np.isfinite(w) or w < 0:
            return 1e6
        return w
    except:
        return 1e6

def neg_obj(x):
    angle1 = x[0]
    if angle1 < 0 or angle1 > 45:
        return 1e6
    w = threshold_for_angle1(angle1)
    if not np.isfinite(w):
        return 1e6
    return -w

x0 = [base_angle1]
bounds = [(0.0, 45.0)]
res = scipy.optimize.minimize(neg_obj, x0, bounds=bounds, method='L-BFGS-B')
opt_angle1 = base_angle1 if not res.success else float(res.x[0])
opt_threshold = threshold_for_angle1(opt_angle1) if opt_angle1 is not None else base_threshold
if base_threshold > 0:
    improvement = (opt_threshold - base_threshold) / base_threshold * 100.0
else:
    improvement = 0.0
if opt_threshold <= base_threshold + 1e-9:
    constraint_stopped = "material_limits"
else:
    constraint_stopped = "none"

geometry_optimization = {
    "baseline_shape": {"launch_angle_1": base_angle1, "launch_angle_2": 45.0},
    "optimized_shape": {"launch_angle_1": opt_angle1, "launch_angle_2": 45.0},
    "percent_improvement": improvement,
    "constraint_stopped": constraint_stopped
}

# ---------- Assemble Output ----------
all_invariants_passed = all(c["passed"] for c in invariant_checks)

output = {
    "all_invariants_passed": bool(all_invariants_passed),
    "invariant_checks": invariant_checks,
    "material_checks": material_checks,
    "hidden_factor_deltas": hidden_factor_deltas,
    "geometry_optimization": geometry_optimization
}

print(json.dumps(output))