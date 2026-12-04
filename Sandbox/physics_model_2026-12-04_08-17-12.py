import numpy as np
import sympy as sp
from scipy import optimize

# Pre‑compute symbolic expression for the maximum allowable wheel radius
_theta, _tau, _m, _g, _Crr = sp.symbols('theta tau m g C_rr', positive=True, real=True)
_r_max_expr = _tau / (_m * _g * (sp.sin(_theta) + _Crr * sp.cos(_theta)))
_r_max_func = sp.lambdify((_tau, _m, _g, _Crr, _theta), _r_max_expr, modules='numpy')


class Solver:
    def __init__(
        self,
        *,
        rover_mass: float = 12.0,                     # kg
        total_motor_torque: float = 6.0,              # Nm
        wheel_radius: float = 0.08,                   # m (initial design)
        incline_angle: float = 25.0,                  # deg
        coefficient_static_friction: float = 0.7,     # dimensionless
        rolling_resistance_coefficient: float = 0.025,  # dimensionless
        standard_gravity: float = 9.80665,            # m/s^2
        wheel_radius_min: float = 0.03,               # m (geometric lower bound)
        wheel_radius_max: float = 0.25,               # m (geometric upper bound)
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

    # --------------------------------------------------------------------- #
    # Private helpers – pure numeric calculations
    # --------------------------------------------------------------------- #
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
        # Uses the cached symbolic expression
        return _r_max_func(
            self.total_motor_torque,
            self.rover_mass,
            self.g,
            self.rolling_resistance_coefficient,
            self._theta_rad(),
        )

    def _optimal_radius(self) -> float | None:
        """
        Smallest radius within geometric bounds that satisfies torque limit.
        Returns None if no radius in the admissible interval can satisfy the torque condition.
        """
        r_max_allowed = self._max_allowable_radius()
        # Feasibility check against geometric bounds
        if r_max_allowed < self.wheel_radius_min:
            return None
        # Any radius <= r_max_allowed works; choose the smallest allowed by geometry
        return max(self.wheel_radius_min, min(self.wheel_radius, r_max_allowed))

    # --------------------------------------------------------------------- #
    # Public solve method
    # --------------------------------------------------------------------- #
    def solve(self) -> dict[str, float]:
        theta = self.incline_angle
        r = self.wheel_radius

        # Core forces
        f_req = self._force_required()
        f_tract = self._tractive_force(r)
        f_trac_limit = self._traction_limit_force()

        # Feasibility flags (1.0 = True, 0.0 = False for JSON‑compatibility)
        torque_feasible = float(self._torque_limited_feasible(r))
        traction_feasible = float(self._traction_limited_feasible())

        # Optimum radius under constraints
        r_opt = self._optimal_radius()
        r_opt_val = float(r_opt) if r_opt is not None else np.nan

        # Max incline angle limited by traction (theta_max_trac)
        theta_max_trac_rad = np.arctan(self.coefficient_static_friction - self.rolling_resistance_coefficient)
        theta_max_trac_deg = np.rad2deg(theta_max_trac_rad)

        # Max incline angle limited by torque for the current wheel radius
        # Rearranged from tau / r = m g (sinθ + C_rr cosθ)
        # Solve for θ numerically to avoid singularities at extreme angles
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
            theta_max_torque_deg = np.nan  # No solution in [0, 90°)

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


if __name__ == "__main__":
    solver = Solver()
    out = solver.solve()
    print("=== Rover Hill‑Climbing Assessment ===")
    print(f"Incline angle: {out['incline_angle_deg']:.2f} deg")
    print(f"Wheel radius: {out['wheel_radius_m']:.3f} m")
    print(f"Tractive force (available): {out['tractive_force_n']:.2f} N")
    print(f"Force required to climb: {out['required_force_n']:.2f} N")
    print(f"Traction limit (μ·N): {out['traction_limit_force_n']:.2f} N")
    print(f"Torque‑limited feasibility: {'YES' if out['torque_limited_feasible'] else 'NO'}")
    print(f"Traction‑limited feasibility: {'YES' if out['traction_limited_feasible'] else 'NO'}")
    if not np.isnan(out['optimal_wheel_radius_m']):
        print(f"Optimal wheel radius within bounds: {out['optimal_wheel_radius_m']:.3f} m")
    else:
        print("No feasible wheel radius satisfies torque requirement within geometric bounds.")
    print(f"Maximum incline (traction limited): {out['max_incline_traction_limited_deg']:.2f} deg")
    if not np.isnan(out['max_incline_torque_limited_deg']):
        print(f"Maximum incline (torque limited for current radius): {out['max_incline_torque_limited_deg']:.2f} deg")
    else:
        print("Torque limit does not permit climbing any angle with the current radius.")