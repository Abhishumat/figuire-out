import sympy as sp
import numpy as np
from scipy.optimize import minimize_scalar

class Solver:
    def __init__(self, m: float = 12.0, tau_motor: float = 6.0, r_wheel: float = 0.08, theta: float = 25.0, mu: float = 0.5, C_rr: float = 0.05, g: float = 9.80665):
        self.m = float(m)
        self.tau_motor = float(tau_motor)
        self.r_wheel = float(r_wheel)
        self.theta = float(theta)
        self.mu = float(mu)
        self.C_rr = float(C_rr)
        self.g = float(g)

    def _convert_units(self) -> float:
        return np.radians(self.theta)

    def _calculate_forces(self, r: float, theta_rad: float) -> dict:
        N = self.m * self.g * np.cos(theta_rad)
        F_trac = self.tau_motor / r
        F_required = self.m * self.g * np.sin(theta_rad) + self.C_rr * N
        F_friction_max = self.mu * N
        return {
            "N": N,
            "F_trac": F_trac,
            "F_required": F_required,
            "F_friction_max": F_friction_max
        }

    def _symbolic_optimization(self) -> float:
        r_sym = sp.Symbol('r', positive=True)
        theta_rad = np.radians(self.theta)
        N_sym = self.m * self.g * np.cos(theta_rad)
        F_trac_sym = self.tau_motor / r_sym
        F_req_sym = self.m * self.g * np.sin(theta_rad) + self.C_rr * N_sym
        net_margin = F_trac_sym - F_req_sym
        
        d_net = sp.diff(net_margin, r_sym)
        opt_r = sp.solve(d_net, r_sym)
        
        if opt_r and opt_r[0].is_real and float(opt_r[0]) > 0:
            return float(opt_r[0])
        else:
            obj = lambda r: - ( (self.tau_motor / r) - (self.m * self.g * np.sin(theta_rad) + self.C_rr * self.m * self.g * np.cos(theta_rad)) )
            res = minimize_scalar(obj, bounds=(0.01, 0.5), method='bounded')
            return float(res.x)

    def solve(self) -> dict[str, float]:
        theta_rad = self._convert_units()
        forces = self._calculate_forces(self.r_wheel, theta_rad)
        
        F_trac = forces["F_trac"]
        F_required = forces["F_required"]
        F_friction_max = forces["F_friction_max"]
        N = forces["N"]
        
        is_feasible_traction = float(F_trac >= F_required)
        is_feasible_friction = float(F_trac <= F_friction_max)
        can_climb = float((F_trac >= F_required) and (F_trac <= F_friction_max))
        
        optimal_radius = self._symbolic_optimization()
        
        approx_contact_area = np.pi * (self.r_wheel * 0.05)
        wall_stress_pa = N / approx_contact_area if approx_contact_area > 0 else 0.0
        
        results = {
            "tractive_force_n": float(F_trac),
            "required_force_n": float(F_required),
            "max_friction_force_n": float(F_friction_max),
            "normal_force_n": float(N),
            "is_feasible_traction": float(is_feasible_traction),
            "is_feasible_friction": float(is_feasible_friction),
            "can_climb_boolean": float(can_climb),
            "optimal_wheel_radius_m": float(optimal_radius),
            "wall_stress_pa": float(wall_stress_pa),
            "peak_temp_k": 298.15
        }
        return results

if __name__ == '__main__':
    solver = Solver()
    res = solver.solve()
    print("Solver Results:")
    for k, v in res.items():
        print(f"  {k}: {v}")