import sympy as sp
import numpy as np
from scipy.optimize import fsolve

class Solver:
    def __init__(self, v_0: float = 20.0, theta: float = np.pi/6, V_w: float = 0.0, g: float = 9.81, h_0: float = 0.0) -> None:
        self.v_0 = v_0
        self.theta_val = theta
        self.V_w_initial = V_w
        self.g = g
        self.h_0 = h_0

    def _derive_range_expression(self):
        v0, theta, Vw, g, h0 = sp.symbols('v_0 theta V_w g h_0', real=True, positive=True)
        discriminant = (v0 * sp.sin(theta))**2 + 2 * g * h0
        t_flight = (v0 * sp.sin(theta) + sp.sqrt(discriminant)) / g
        R = (v0 * sp.cos(theta) + Vw) * t_flight
        return R

    def _find_optimal_angle_relation(self):
        v0, theta, Vw, g, h0 = sp.symbols('v_0 theta V_w g h_0', real=True)
        R = self._derive_range_expression()
        dR_dtheta = sp.diff(R, theta)
        return dR_dtheta

    def _solve_wind_speed(self) -> float:
        v0 = self.v_0
        g = self.g
        h0 = self.h_0
        target_theta = self.theta_val
        
        theta_sym, v0_sym, Vw_sym, g_sym, h0_sym = sp.symbols('theta v_0 V_w g h_0', real=True)
        R_expr = (v0_sym * sp.cos(theta_sym) + Vw_sym) / g_sym * (v0_sym * sp.sin(theta_sym) + sp.sqrt((v0_sym * sp.sin(theta_sym))**2 + 2 * g_sym * h0_sym))
        dR = sp.diff(R_expr, theta_sym)
        
        f_lambdified = sp.lambdify((theta_sym, v0_sym, Vw_sym, g_sym, h0_sym), dR, 'numpy')

        def objective(Vw_val):
            val = Vw_val[0]
            if v0 + val <= 0:
                return 1e6
            return float(f_lambdified(target_theta, v0, val, g, h0))

        V_w_solution = fsolve(objective, [self.V_w_initial])
        return float(V_w_solution[0])

    def solve(self):
        V_w_crit = self._solve_wind_speed()
        return V_w_crit

if __name__ == '__main__':
    solver = Solver(v_0=20.0, theta=np.pi/6, g=9.81, h_0=0.0)
    wind_speed = solver.solve()
    print(f"Critical Wind Speed (V_w): {wind_speed:.4f} m/s")