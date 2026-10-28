import numpy as np, sympy as sp, scipy
from typing import Union, Optional

class Solver:
    def __init__(
        self,
        theta: float = np.pi / 6,
        v_0: float = 20.0,
        g: float = 9.80665,
        gamma: float = 0.1,
    ) -> None:
        self.theta = float(theta)
        self.v_0 = float(v_0)
        self.g = float(g)
        self.gamma = float(gamma)
        self._validate_inputs()

    def _validate_inputs(self) -> None:
        if not (0.0 < self.theta < np.pi / 2.0):
            raise ValueError("Launch angle theta must be strictly between 0 and pi/2 radians.")
        if self.v_0 <= 0.0:
            raise ValueError("Initial launch speed v_0 must be strictly positive.")
        if self.g <= 0.0:
            raise ValueError("Gravitational acceleration g must be strictly positive.")
        if self.gamma <= 0.0:
            raise ValueError("Damping coefficient gamma (b/m) must be strictly positive for finite wind speed.")

    def _get_symbolic_flight_time(
        self,
        theta_sym: sp.Symbol,
        v0_sym: sp.Symbol,
        g_sym: sp.Symbol,
        gamma_sym: sp.Symbol,
    ) -> sp.Expr:
        xi = 1 + (gamma_sym * v0_sym * sp.sin(theta_sym)) / g_sym
        arg = -xi * sp.exp(-xi)
        w_lambert = sp.LambertW(arg, 0)
        t_flight = (w_lambert + xi) / gamma_sym
        return t_flight

    def _get_symbolic_critical_wind(self) -> sp.Expr:
        theta_s, v0_s, g_s, gamma_s = sp.symbols("theta v_0 g gamma", positive=True)
        t_s = self._get_symbolic_flight_time(theta_s, v0_s, g_s, gamma_s)

        exp_term = sp.exp(-gamma_s * t_s)
        numerator = sp.tan(theta_s) * (g_s * t_s - v0_s * sp.sin(theta_s)) - v0_s * sp.cos(theta_s) * exp_term
        denominator = 1 - exp_term

        w_sym = numerator / denominator
        return w_sym

    def solve(self) -> sp.Expr:
        theta_s, v0_s, g_s, gamma_s = sp.symbols("theta v_0 g gamma", positive=True)
        w_expr = self._get_symbolic_critical_wind()

        critical_w = w_expr.subs({
            theta_s: self.theta,
            v0_s: self.v_0,
            g_s: self.g,
            gamma_s: self.gamma,
        }).evalf()

        return critical_w

if __name__ == "__main__":
    solver = Solver(theta=np.pi / 6, v_0=20.0, g=9.80665, gamma=0.1)
    result = solver.solve()
    print(f"Critical horizontal wind speed: {float(result):.4f} m/s")