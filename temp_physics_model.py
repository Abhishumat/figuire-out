import numpy as np, sympy as sp, scipy
from scipy.integrate import solve_ivp
from scipy.optimize import root_scalar

class Solver:
    def __init__(
        self,
        v_0: float,
        m: float,
        C_d: float,
        A: float,
        w: float = 0.0,
        g: float = 9.80665,
        rho: float = 1.225
    ) -> None:
        self.v_0 = float(v_0)
        self.m = float(m)
        self.C_d = float(C_d)
        self.A = float(A)
        self.w = float(w)
        self.g = float(g)
        self.rho = float(rho)

    def _equations_of_motion(self, t: float, state: np.ndarray, wind_speed: float) -> list[float]:
        x, y, vx, vy = state
        u = vx - wind_speed
        v = vy
        v_rel = np.hypot(u, v)
        drag_force_over_m = 0.5 * self.rho * self.C_d * self.A * v_rel / self.m
        ax = -drag_force_over_m * u
        ay = -self.g - drag_force_over_m * v
        return [vx, vy, ax, ay]

    def _simulate_trajectory(self, theta_rad: float, wind_speed: float) -> float:
        vx0 = self.v_0 * np.cos(theta_rad)
        vy0 = self.v_0 * np.sin(theta_rad)
        initial_state = [0.0, 0.0, vx0, vy0]

        def ground_event(t: float, state: np.ndarray) -> float:
            if t < 1e-4:
                return 1.0
            return state[1]

        ground_event.terminal = True
        ground_event.direction = -1

        t_flight_est = 2.0 * max(vy0, 1.0) / self.g + 10.0
        sol = solve_ivp(
            fun=lambda t, s: self._equations_of_motion(t, s, wind_speed),
            t_span=(0.0, max(60.0, 3.0 * t_flight_est)),
            y0=initial_state,
            events=ground_event,
            rtol=1e-8,
            atol=1e-10,
            max_step=0.05
        )

        if sol.t_events and len(sol.t_events[0]) > 0:
            final_x = sol.y_events[0][0][0]
            return float(final_x)
        return float(sol.y[0][-1])

    def _d_range_d_theta(self, theta_rad: float, wind_speed: float, d_theta: float = 1e-5) -> float:
        r_plus = self._simulate_trajectory(theta_rad + d_theta, wind_speed)
        r_minus = self._simulate_trajectory(theta_rad - d_theta, wind_speed)
        return (r_plus - r_minus) / (2.0 * d_theta)

    def _d2_range_d_theta2(self, theta_rad: float, wind_speed: float, d_theta: float = 1e-5) -> float:
        r_plus = self._simulate_trajectory(theta_rad + d_theta, wind_speed)
        r_center = self._simulate_trajectory(theta_rad, wind_speed)
        r_minus = self._simulate_trajectory(theta_rad - d_theta, wind_speed)
        return (r_plus - 2.0 * r_center + r_minus) / (d_theta ** 2)

    def solve(self) -> dict[str, float]:
        theta_crit = np.pi / 4.0

        if self.C_d <= 0.0 or self.A <= 0.0 or self.rho <= 0.0:
            return {
                "critical_wind_speed": 0.0,
                "range_at_45_deg": float(self.v_0**2 / self.g),
                "d_range_d_theta": 0.0,
                "d2_range_d_theta2": float(-2.0 * self.v_0**2 / self.g)
            }

        def objective(w_candidate: float) -> float:
            return self._d_range_d_theta(theta_crit, w_candidate)

        w_low = 0.0
        f_low = objective(w_low)

        if abs(f_low) < 1e-6:
            w_crit = 0.0
        else:
            w_high = max(self.v_0 * 0.5, 5.0)
            f_high = objective(w_high)
            step_count = 0
            while f_low * f_high > 0 and step_count < 20:
                w_high *= 1.5
                f_high = objective(w_high)
                step_count += 1

            if f_low * f_high > 0:
                res = root_scalar(objective, x0=self.w, x1=self.v_0 * 0.2, method="secant")
                w_crit = float(res.root)
            else:
                res = root_scalar(objective, bracket=[w_low, w_high], method="brentq")
                w_crit = float(res.root)

        range_val = self._simulate_trajectory(theta_crit, w_crit)
        d1 = self._d_range_d_theta(theta_crit, w_crit)
        d2 = self._d2_range_d_theta2(theta_crit, w_crit)

        return {
            "critical_wind_speed": w_crit,
            "range_at_45_deg": range_val,
            "d_range_d_theta": d1,
            "d2_range_d_theta2": d2
        }

if __name__ == "__main__":
    solver = Solver(
        v_0=50.0,
        m=0.145,
        C_d=0.3,
        A=0.0042,
        w=0.0,
        g=9.80665,
        rho=1.225
    )
    result = solver.solve()
    print("Optimization results for 45-degree launch optimality:")
    for key, val in result.items():
        print(f"  {key}: {val:.6f}")