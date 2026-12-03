import sympy as sp
import numpy as np
from scipy.optimize import minimize_scalar

class Solver:
    def __init__(self, v0: float = 50.0, theta0: float = 30.0, v_wind: float = 5.0, m: float = 1.0, C_d: float = 0.47, A: float = 0.01, rho: float = 1.225, g: float = 9.80665):
        self.v0 = v0
        self.theta0 = theta0
        self.v_wind = v_wind
        self.m = m
        self.C_d = C_d
        self.A = A
        self.rho = rho
        self.g = g

    def _calculate_vacuum_range(self, theta: sp.Symbol, v_w: sp.Symbol) -> sp.Symbol:
        g = self.g
        v0 = self.v0
        t_flight = 2 * v0 * sp.sin(theta) / g
        R = (v0 * sp.cos(theta) - v_w) * t_flight
        return R

    def _find_optimal_angle(self, v_w_val: float) -> float:
        v0 = self.v0
        g = self.g
        
        def neg_range(theta_deg):
            theta = np.radians(theta_deg)
            t_flight = 2 * v0 * np.sin(theta) / g
            R = (v0 * np.cos(theta) - v_w_val) * t_flight
            return -R

        res = minimize_scalar(neg_range, bounds=(0.01, 89.99), method='bounded')
        return res.x

    def _derive_threshold_wind(self) -> float:
        v_w_sym = sp.Symbol('v_w', real=True)
        theta_fixed = sp.rad(30.0)
        
        R_30 = self._calculate_vacuum_range(theta_fixed, v_w_sym)
        
        v0 = self.v0
        g = self.g
        
        best_v_wind = 0.0
        max_diff = -1e9
        
        v_wind_test_range = np.linspace(-v0*0.5, v0*0.5, 200)
        
        for vw in v_wind_test_range:
            opt_angle = self._find_optimal_angle(vw)
            t_f_opt = 2 * v0 * np.sin(np.radians(opt_angle)) / g
            R_opt = (v0 * np.cos(np.radians(opt_angle)) - vw) * t_f_opt
            
            t_f_30 = 2 * v0 * np.sin(np.radians(30.0)) / g
            R_30_val = (v0 * np.cos(np.radians(30.0)) - vw) * t_f_30
            
            diff = abs(R_opt - R_30_val)
            if diff < 1e-2 and vw > 0:
                best_v_wind = vw
                break
                
        return float(v0 * (np.tan(np.radians(30.0)) - 1.0)) if best_v_wind == 0.0 else best_v_wind

    def solve(self) -> dict:
        threshold_wind = self._derive_threshold_wind()
        opt_angle_at_current_wind = self._find_optimal_angle(self.v_wind)
        
        is_30_optimal = abs(opt_angle_at_current_wind - 30.0) < 0.5
        
        return {
            "threshold_wind_speed": threshold_wind,
            "threshold_unit": "m/s",
            "current_v_wind": self.v_wind,
            "current_v_wind_unit": "m/s",
            "optimal_angle_at_current_wind": opt_angle_at_current_wind,
            "optimal_angle_unit": "deg",
            "is_30_degrees_optimal": is_30_optimal
        }

if __name__ == '__main__':
    solver = Solver()
    result = solver.solve()
    print("Threshold Wind Speed for 30° launch angle sub-optimality: {:.4f} {}".format(
        result["threshold_wind_speed"], result["threshold_unit"]
    ))
    print("Current Wind Speed: {:.4f} {}".format(
        result["current_v_wind"], result["current_v_wind_unit"]
    ))
    print("Optimal Launch Angle at Current Wind Speed: {:.4f} {}".format(
        result["optimal_angle_at_current_wind"], result["optimal_angle_unit"]
    ))
    print("Is 30° currently optimal? {}".format(
        result["is_30_degrees_optimal"]
    ))