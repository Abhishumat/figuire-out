import numpy as np, sympy as sp, scipy
from scipy.integrate import solve_ivp; from scipy.optimize import minimize_scalar, root_scalar; from typing import Dict, Any

class Solver:
    def __init__(
        self,
        v_0: float = 50.0,
        w: float = 5.0,
        delta_theta_deg: float = 1.0,
        m: float = 0.145,
        C_d: float = 0.3,
        A: float = 0.0042,
        g: float = 9.80665,
        rho: float = 1.225
    ) -> None:
        self.v_0 = float(v_0)
        self.w = float(w)
        self.delta_theta_deg = float(delta_theta_deg)
        self.m = float(m)
        self.C_d = float(C_d)
        self.A = float(A)
        self.g = float(g)
        self.rho = float(rho)
        self.k_drag = 0.5 * self.rho * self.C_d * self.A / self.m

    def _symbolic_deviation_analysis(self) -> Dict[str, Any]:
        theta, v0, g_sym, aw = sp.symbols('theta v_0 g a_w', positive=True, real=True)
        t_flight = 2 * v0 * sp.sin(theta) / g_sym
        R = v0 * sp.cos(theta) * t_flight + sp.Rational(1, 2) * aw * (t_flight ** 2)
        R = sp.simplify(R)
        dR_dtheta = sp.diff(R, theta)
        dR_at_45 = dR_dtheta.subs(theta, sp.pi / 4)
        opt_condition = sp.Eq(sp.cos(2 * theta) + (aw / g_sym) * sp.sin(2 * theta), 0)
        theta_opt_symbolic = sp.Rational(1, 2) * sp.atan(-g_sym / aw)
        return {
            'range_formula': R,
            'dR_dtheta': dR_dtheta,
            'dR_dtheta_at_45': dR_at_45,
            'theta_opt_formula': theta_opt_symbolic,
            'critical_wind_speed_strict': 0.0
        }

    def _projectile_dynamics(self, t: float, state: np.ndarray, wind_x: float) -> np.ndarray:
        x, y, vx, vy = state
        rel_vx = vx - wind_x
        rel_vy = vy
        rel_speed = np.hypot(rel_vx, rel_vy)
        ax = -self.k_drag * rel_speed * rel_vx
        ay = -self.g - self.k_drag * rel_speed * rel_vy
        return np.array([vx, vy, ax, ay], dtype=float)

    def _compute_range(self, theta_rad: float, wind_x: float) -> float:
        vx0 = self.v_0 * np.cos(theta_rad)
        vy0 = self.v_0 * np.sin(theta_rad)
        t_est = 2.0 * vy0 / self.g
        
        def hit_ground(t: float, state: np.ndarray, wind_x: float) -> float:
            return state[1]
        
        hit_ground.terminal = True
        hit_ground.direction = -1

        sol = solve_ivp(
            self._projectile_dynamics,
            t_span=(0.0, max(10.0, 3.0 * t_est)),
            y0=[0.0, 0.0, vx0, vy0],
            args=(wind_x,),
            events=hit_ground,
            rtol=1e-8,
            atol=1e-8,
            max_step=0.05
        )

        if sol.t_events and len(sol.t_events[0]) > 0:
            return float(sol.y_events[0][0][0])
        return float(sol.y[0, -1])

    def _find_optimal_angle(self, wind_x: float) -> float:
        res = minimize_scalar(
            lambda th: -self._compute_range(th, wind_x),
            bounds=(np.radians(10.0), np.radians(80.0)),
            method='bounded',
            options={'xatol': 1e-5}
        )
        return float(res.x)

    def _find_critical_wind_speed_for_tolerance(self) -> float:
        theta_0 = self._find_optimal_angle(0.0)
        target_deviation = np.radians(self.delta_theta_deg)

        def objective(wind_candidate: float) -> float:
            theta_w = self._find_optimal_angle(wind_candidate)
            return abs(theta_w - theta_0) - target_deviation

        try:
            sol = root_scalar(objective, bracket=[0.0, 50.0], method='brentq', xtol=1e-4)
            return float(sol.root)
        except ValueError:
            return float('nan')

    def solve(self) -> Dict[str, Any]:
        sym_res = self._symbolic_deviation_analysis()
        theta_opt_zero_wind = self._find_optimal_angle(0.0)
        theta_opt_target_wind = self._find_optimal_angle(self.w)
        w_crit = self._find_critical_wind_speed_for_tolerance()

        return {
            "strict_critical_wind_speed": f"{sym_res['critical_wind_speed_strict']} m/s",
            "optimal_angle_at_zero_wind": f"{np.degrees(theta_opt_zero_wind):.3f} degrees",
            "optimal_angle_at_target_wind": f"{np.degrees(theta_opt_target_wind):.3f} degrees",
            "wind_speed_for_threshold_deviation": f"{w_crit:.3f} m/s",
            "threshold_deviation_specified": f"{self.delta_theta_deg} degrees",
            "analytical_dR_dtheta_at_45": str(sym_res['dR_dtheta_at_45']),
            "conclusion": "Any infinitesimal non-zero wind speed (w != 0) shifts the optimal launch angle from 45 degrees."
        }

if __name__ == '__main__':
    solver = Solver(v_0=50.0, w=5.0, delta_theta_deg=1.0)
    result = solver.solve()
    for key, value in result.items():
        print(f"{key}: {value}")