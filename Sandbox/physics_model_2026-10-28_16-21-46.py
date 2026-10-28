import numpy as np, sympy as sp, scipy
from typing import Tuple, Dict, Any, Union
from scipy.integrate import solve_ivp
from scipy.optimize import root_scalar

class Solver:
    def __init__(
        self,
        theta_target: float = np.pi / 6,
        v_0: float = 50.0,
        g: float = 9.80665,
        rho_air: float = 1.225,
        mass: float = 0.145,
        drag_coeff: float = 0.47,
        radius: float = 0.0366
    ) -> None:
        self.theta_target: float = theta_target
        self.v_0: float = v_0
        self.g: float = g
        self.rho_air: float = rho_air
        self.mass: float = mass
        self.drag_coeff: drag_coeff = drag_coeff
        self.cross_sectional_area: float = np.pi * (radius ** 2)
        self.drag_factor: float = 0.5 * self.rho_air * self.drag_coeff * self.cross_sectional_area / self.mass

    def _equations_of_motion(self, t: float, state: np.ndarray, v_wind: float) -> list:
        x, y, vx, vy = state
        u_rel = vx - v_wind
        v_rel = vy
        speed_rel = np.hypot(u_rel, v_rel)
        ax = -self.drag_factor * speed_rel * u_rel
        ay = -self.g - self.drag_factor * speed_rel * v_rel
        return [vx, vy, ax, ay]

    def _simulate_trajectory(self, theta: float, v_wind: float) -> float:
        vx0 = self.v_0 * np.cos(theta)
        vy0 = self.v_0 * np.sin(theta)
        initial_state = [0.0, 0.0, vx0, vy0]

        def ground_event(t: float, state: np.ndarray, *args) -> float:
            return state[1]

        ground_event.terminal = True
        ground_event.direction = -1

        t_flight_approx = 2.0 * vy0 / self.g
        t_span = (0.0, max(2.0, t_flight_approx * 3.0))

        sol = solve_ivp(
            fun=self._equations_of_motion,
            t_span=t_span,
            y0=initial_state,
            args=(v_wind,),
            events=ground_event,
            rtol=1e-8,
            atol=1e-10,
            dense_output=True
        )

        if len(sol.t_events[0]) > 0:
            t_impact = sol.t_events[0][0]
            impact_state = sol.sol(t_impact)
            return float(impact_state[0])
        return 0.0

    def _d_range_d_theta(self, theta: float, v_wind: float, d_theta: float = 1e-4) -> float:
        r_plus = self._simulate_trajectory(theta + d_theta, v_wind)
        r_minus = self._simulate_trajectory(theta - d_theta, v_wind)
        return (r_plus - r_minus) / (2.0 * d_theta)

    def solve(self) -> Dict[str, Union[float, str]]:
        objective = lambda vw: self._d_range_d_theta(self.theta_target, vw)
        bracket_low = -3.0 * self.v_0
        bracket_high = self.v_0

        sol = root_scalar(objective, bracket=[bracket_low, bracket_high], method='brentq', xtol=1e-5)
        
        if not sol.converged:
            raise RuntimeError("Root finding failed to determine critical wind velocity.")

        critical_v_wind = float(sol.root)
        return {
            "critical_wind_velocity": critical_v_wind,
            "unit": "m/s",
            "description": f"Critical horizontal wind velocity: {critical_v_wind:.4f} m/s (negative denotes headwind)"
        }

if __name__ == '__main__':
    solver = Solver()
    result = solver.solve()
    print(f"Critical Wind Velocity: {result['critical_wind_velocity']:.4f} {result['unit']}")