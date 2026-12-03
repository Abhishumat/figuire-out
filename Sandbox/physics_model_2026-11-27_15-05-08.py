import sympy as sp
import numpy as np

class Solver:
    def __init__(self, v_0: float = 20.0, V_wind: float = 0.0, theta: float = np.pi / 6, g: float = 9.81) -> None:
        self.v_0 = v_0
        self.V_wind = V_wind
        self.theta = theta
        self.g = g

    def _derive_range_expression(self):
        v0, theta, g, V_w = sp.symbols('v_0 theta g V_wind', real=True)
        t_flight = 2 * v0 * sp.sin(theta) / g
        R = (v0 * sp.cos(theta) + V_w) * t_flight
        return R

    def _derive_optimal_wind_speed(self):
        v0, theta, V_w = sp.symbols('v_0 theta V_wind', real=True)
        # dR/dtheta = 0 condition: v0^2 * cos(2*theta) + v0 * V_wind * cos(theta) = 0
        cond = v0**2 * sp.cos(2 * theta) + v0 * V_w * sp.cos(theta)
        solution = sp.solve(cond, V_w)
        return solution[0]

    def solve(self):
        v0_sym, theta_sym, g_sym, V_w_sym = sp.symbols('v_0 theta g V_wind', real=True)
        
        # Derive the general wind speed formula for a given optimal angle
        wind_speed_expr = self._derive_optimal_wind_speed()
        
        # Substitute the specific angle theta = 30 degrees (pi/6)
        target_theta = sp.pi / 6
        subbed_wind_expr = wind_speed_expr.subs(theta_sym, target_theta)
        
        # Evaluate symbolically and numerically
        symbolic_result = subbed_wind_expr * v0_sym
        
        # Calculate numerical result using the provided v_0
        numerical_result = subbed_wind_expr.subs(v0_sym, self.v_0)
        
        # Determine head-wind vs tail-wind scenario
        val = float(numerical_result.evalf())
        wind_type = "Head-wind" if val < 0 else "Tail-wind" if val > 0 else "No wind"
        
        return {
            "symbolic_formula": wind_speed_expr,
            "symbolic_result_at_30_deg": symbolic_result,
            "numerical_wind_speed": val,
            "unit": "m/s",
            "scenario": wind_type
        }

if __name__ == '__main__':
    solver = Solver(v_0=25.0)
    result = solver.solve()
    print("Symbolic Formula for V_wind (general theta):", result["symbolic_formula"])
    print("Symbolic Result at theta = 30 deg:", result["symbolic_result_at_30_deg"])
    print(f"Required Wind Speed for v_0 = 25.0 m/s: {result['numerical_wind_speed']:.4f} {result['unit']}")
    print(f"Scenario: {result['scenario']}")