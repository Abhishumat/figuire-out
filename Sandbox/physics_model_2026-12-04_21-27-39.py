import numpy as np
import sympy as sp
from typing import Dict

# Symbolic derivation performed once at import time
_theta30, _theta45, _v0, _g, _w = sp.symbols('theta30 theta45 v0 g w', positive=True, real=True)

# Range formula with headwind (vacuum)
_range_expr = lambda theta: ((_v0 * sp.cos(theta) - _w) * (2 * _v0 * sp.sin(theta) / _g))

expr30 = _range_expr(_theta30)
expr45 = _range_expr(_theta45)

# Equality condition R30 = R45, solve for w
solution_w = sp.solve(sp.Eq(expr30, expr45), _w)
# solution_w is a list; take the physical (positive) root
_w_solution_sym = solution_w[0] if solution_w else sp.nan
_w_solution_func = sp.lambdify((_v0, _g, _theta30, _theta45), _w_solution_sym, modules="numpy")


class Solver:
    def __init__(
        self,
        projectile_mass: float = 0.5,                # kg
        launch_speed: float = 25.0,                  # m/s
        launch_angle_30: float = 30.0,               # deg
        launch_angle_45: float = 45.0,               # deg
        headwind_speed: float = 0.0,                 # m/s (initial guess / placeholder)
        projectile_diameter: float = 0.05,           # m
        g: float = 9.80665,                          # m/s^2
        air_density: float = 1.225,                  # kg/m^3
        drag_coefficient: float = 0.47,
    ):
        self.projectile_mass = projectile_mass
        self.launch_speed = launch_speed
        self.launch_angle_30 = launch_angle_30
        self.launch_angle_45 = launch_angle_45
        self.headwind_speed = headwind_speed
        self.projectile_diameter = projectile_diameter
        self.g = g
        self.air_density = air_density
        self.drag_coefficient = drag_coefficient

        # Derived geometric property
        self.cross_sectional_area = np.pi * (self.projectile_diameter ** 2) / 4.0

    # -----------------------------------------------------------------------
    # Private helpers
    # -----------------------------------------------------------------------
    def _range_vacuum(self, theta_deg: float, w: float) -> float:
        """
        Vacuum ground range with a constant headwind w (positive = opposing motion).
        """
        theta_rad = np.deg2rad(theta_deg)
        v0 = self.launch_speed
        g = self.g
        horizontal_component = v0 * np.cos(theta_rad) - w
        if horizontal_component <= 0:
            return 0.0  # projectile cannot move forward
        flight_time = (2 * v0 * np.sin(theta_rad)) / g
        return horizontal_component * flight_time

    def _crossover_wind(self) -> float:
        """
        Analytic solution for wind speed at which R30 = R45 (vacuum model).
        Returns a positive wind speed; if non‑physical returns np.nan.
        """
        v0 = self.launch_speed
        g = self.g
        theta30 = np.deg2rad(self.launch_angle_30)
        theta45 = np.deg2rad(self.launch_angle_45)

        w_val = _w_solution_func(v0, g, theta30, theta45)

        # Ensure physical validity (must be less than horizontal component of both launches)
        max_allowed = min(v0 * np.cos(theta30), v0 * np.cos(theta45))
        if np.isnan(w_val) or w_val < 0 or w_val >= max_allowed:
            return np.nan
        return float(w_val)

    def _max_allowed_wind(self) -> float:
        """
        Maximum headwind that still yields forward motion for both launch angles.
        """
        v0 = self.launch_speed
        max30 = v0 * np.cos(np.deg2rad(self.launch_angle_30))
        max45 = v0 * np.cos(np.deg2rad(self.launch_angle_45))
        return float(min(max30, max45))

    # -----------------------------------------------------------------------
    # Public solve method
    # -----------------------------------------------------------------------
    def solve(self) -> Dict[str, float]:
        """
        Compute ranges for the two launch angles, the crossover wind speed,
        and physical limit indicators.
        Returns a dictionary of float results.
        """
        # Ranges at zero wind (useful baseline)
        range30_no_wind = self._range_vacuum(self.launch_angle_30, 0.0)
        range45_no_wind = self._range_vacuum(self.launch_angle_45, 0.0)

        # Crossover wind speed (vacuum model)
        crossover_w = self._crossover_wind()

        # Ranges at the crossover wind (if valid)
        if not np.isnan(crossover_w):
            range30_at_cross = self._range_vacuum(self.launch_angle_30, crossover_w)
            range45_at_cross = self._range_vacuum(self.launch_angle_45, crossover_w)
        else:
            range30_at_cross = np.nan
            range45_at_cross = np.nan

        # Physical limits
        max_headwind = self._max_allowed_wind()

        result = {
            "range_30_no_wind_m": float(range30_no_wind),
            "range_45_no_wind_m": float(range45_no_wind),
            "crossover_wind_m_s": float(crossover_w) if not np.isnan(crossover_w) else np.nan,
            "range_30_at_crossover_m": float(range30_at_cross) if not np.isnan(range30_at_cross) else np.nan,
            "range_45_at_crossover_m": float(range45_at_cross) if not np.isnan(range45_at_cross) else np.nan,
            "max_allowed_wind_m_s": float(max_headwind),
        }
        return result


if __name__ == "__main__":
    solver = Solver()
    out = solver.solve()
    print(f"Range at 30° without wind: {out['range_30_no_wind_m']:.2f} m")
    print(f"Range at 45° without wind: {out['range_45_no_wind_m']:.2f} m")
    if not np.isnan(out["crossover_wind_m_s"]):
        print(f"Crossover headwind speed (30° outperforms 45°): {out['crossover_wind_m_s']:.2f} m/s")
        print(f"Range at 30° with crossover wind: {out['range_30_at_crossover_m']:.2f} m")
        print(f"Range at 45° with crossover wind: {out['range_45_at_crossover_m']:.2f} m")
    else:
        print("No physical crossover wind speed found within forward‑motion limits.")
    print(f"Maximum permissible headwind for forward motion: {out['max_allowed_wind_m_s']:.2f} m/s")