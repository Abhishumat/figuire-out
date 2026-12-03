import math
import numpy as np
import sympy as sp


class Solver:
    def __init__(
        self,
        *,
        projectile_mass: float = 1.0,
        launch_speed: float = 25.0,
        launch_angle_30: float = 30.0,
        launch_angle_45: float = 45.0,
        headwind_speed: float | None = None,
        g: float = 9.80665,
        pi: float = math.pi
    ) -> None:
        self.projectile_mass = projectile_mass
        self.v0 = launch_speed
        self.theta30 = launch_angle_30
        self.theta45 = launch_angle_45
        self.V_w = headwind_speed
        self.g = g
        self.pi = pi

    def _deg2rad(self, deg: float) -> float:
        return deg * self.pi / 180.0

    def _range(self, theta_deg: float, V_w: float) -> float:
        theta = self._deg2rad(theta_deg)
        v_horizontal = self.v0 * math.cos(theta) - V_w
        if v_horizontal <= 0:
            return 0.0
        t_flight = (2 * self.v0 * math.sin(theta)) / self.g
        return v_horizontal * t_flight

    def _analytic_min_headwind(self) -> float | None:
        v0, g = sp.symbols('v0 g', positive=True, real=True)
        th30, th45 = sp.symbols('th30 th45', real=True)
        V_w = sp.symbols('V_w', real=True)

        sin30 = sp.sin(th30)
        cos30 = sp.cos(th30)
        sin45 = sp.sin(th45)
        cos45 = sp.cos(th45)

        expr = (v0 * cos30 - V_w) * (2 * v0 * sin30 / g) - (v0 * cos45 - V_w) * (2 * v0 * sin45 / g)
        
        # Solve equality to find the boundary where ranges are equal, then determine inequality direction
        eq = sp.Eq(expr, 0)
        sol = sp.solve(eq, V_w)
        
        if not sol:
            return None

        bound = sol[0]

        subs_dict = {
            v0: self.v0,
            g: self.g,
            th30: self._deg2rad(self.theta30),
            th45: self._deg2rad(self.theta45),
        }

        bound_val = float(bound.subs(subs_dict).evalf())

        if bound_val < 0:
            bound_val = 0.0

        max_feasible = self.v0 * math.cos(self._deg2rad(self.theta30))
        if bound_val >= max_feasible:
            return None

        return bound_val

    def solve(self) -> dict[str, float]:
        min_wind = self._analytic_min_headwind()
        max_feasible = self.v0 * math.cos(self._deg2rad(self.theta30))

        if min_wind is None:
            result = {
                "min_headwind_m_s": float('nan'),
                "max_feasible_headwind_m_s": max_feasible,
                "range_30_m": float('nan'),
                "range_45_m": float('nan'),
                "feasible": 0.0,
            }
            return result

        R30 = self._range(self.theta30, min_wind)
        R45 = self._range(self.theta45, min_wind)

        result = {
            "min_headwind_m_s": float(min_wind),
            "max_feasible_headwind_m_s": max_feasible,
            "range_30_m": float(R30),
            "range_45_m": float(R45),
            "feasible": 1.0,
        }
        return result


if __name__ == "__main__":
    solver = Solver()
    outputs = solver.solve()
    print(f"Minimum headwind speed for 30° to outrange 45°: {outputs['min_headwind_m_s']:.4f} m/s")
    print(f"Maximum feasible headwind (v0*cos30): {outputs['max_feasible_headwind_m_s']:.4f} m/s")
    print(f"Range at 30° with this headwind: {outputs['range_30_m']:.4f} m")
    print(f"Range at 45° with this headwind: {outputs['range_45_m']:.4f} m")
    print(f"Feasibility flag (1=feasible, 0=not): {int(outputs['feasible'])}")