import numpy as np
import sympy as sp
from typing import Dict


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

    def solve(self) -> Dict[str, float]:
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


if __name__ == "__main__":
    solver = Solver()
    out = solver.solve()
    print(f"Minimum headwind speed for 30° range to exceed 45° range: {out['headwind_speed_m_s']:.3f} m/s")
    print(f"Range at 30°: {out['range_30_deg_m']:.3f} m")
    print(f"Range at 45°: {out['range_45_deg_m']:.3f} m")
    print(f"Forward motion maintained for both angles: {'Yes' if out['forward_motion_ok'] else 'No'}")