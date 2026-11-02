import numpy as np, sympy as sp, scipy
import numpy as np, sympy as sp, scipy; from typing import Dict, Any, Tuple

class Solver:
    def __init__(self, theta: float = 30.0, v_0: float = 20.0, g: float = 9.80665, gamma: float = 0.1) -> None:
        if theta <= 0.0 or theta >= 90.0:
            raise ValueError("Launch angle theta must be strictly between 0 and 90 degrees.")
        if v_0 <= 0.0:
            raise ValueError("Initial velocity v_0 must be strictly positive.")
        if g <= 0.0:
            raise ValueError("Gravitational acceleration g must be strictly positive.")
        if gamma <= 0.0:
            raise ValueError("Drag coefficient per unit mass gamma must be strictly positive.")
            
        self.theta = theta
        self.v_0 = v_0
        self.g = g
        self.gamma = gamma

    def _derive_symbolic_expressions(self) -> Tuple[sp.Expr, sp.Expr, sp.Symbol, sp.Symbol, sp.Symbol, sp.Symbol]:
        theta_sym = sp.Symbol('theta', positive=True)
        v0_sym = sp.Symbol('v_0', positive=True)
        g_sym = sp.Symbol('g', positive=True)
        gamma_sym = sp.Symbol('gamma', positive=True)

        alpha = 1 + gamma_sym * v0_sym * sp.sin(theta_sym) / g_sym
        w_arg = -alpha * sp.exp(-alpha)
        lambert_term = sp.LambertW(w_arg)
        t_flight = (alpha + lambert_term) / gamma_sym

        a_theta = t_flight * (1 - 1 / alpha)
        b_theta = v0_sym * sp.cos(theta_sym) * t_flight / alpha

        d_a = sp.diff(a_theta, theta_sym)
        d_b = sp.diff(b_theta, theta_sym)

        w_critical_sym = -d_b / d_a
        return w_critical_sym, t_flight, theta_sym, v0_sym, g_sym, gamma_sym

    def _compute_asymptotic_acceleration(self) -> float:
        theta_rad = np.radians(self.theta)
        return -float(self.g / np.tan(2.0 * theta_rad))

    def solve(self) -> Dict[str, Any]:
        w_sym, t_sym, th_s, v_s, g_s, gam_s = self._derive_symbolic_expressions()
        
        theta_rad_val = sp.rad(self.theta)
        substitutions = {
            th_s: theta_rad_val,
            v_s: sp.Float(self.v_0),
            g_s: sp.Float(self.g),
            gam_s: sp.Float(self.gamma)
        }

        w_crit_val = float(sp.N(w_sym.subs(substitutions)))
        t_flight_val = float(sp.N(t_sym.subs(substitutions)))
        wind_to_launch_ratio = w_crit_val / self.v_0
        effective_acc = w_crit_val * self.gamma
        asymptotic_acc = self._compute_asymptotic_acceleration()

        return {
            "critical_wind_speed": f"{w_crit_val:.6f} m/s",
            "wind_to_launch_ratio": f"{wind_to_launch_ratio:.6f} (dimensionless)",
            "flight_time": f"{t_flight_val:.6f} s",
            "effective_horizontal_acceleration": f"{effective_acc:.6f} m/s^2",
            "small_drag_limit_acceleration": f"{asymptotic_acc:.6f} m/s^2",
            "launch_angle": f"{self.theta:.2f} degrees",
            "launch_speed": f"{self.v_0:.2f} m/s",
            "drag_parameter_gamma": f"{self.gamma:.4f} s^-1",
            "gravity": f"{self.g:.5f} m/s^2"
        }

if __name__ == '__main__':
    solver = Solver(theta=30.0, v_0=20.0, g=9.80665, gamma=0.1)
    results = solver.solve()
    for key, val in results.items():
        print(f"{key}: {val}")