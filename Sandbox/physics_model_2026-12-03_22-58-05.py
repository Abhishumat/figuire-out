import sympy as sp
import numpy as np

class Solver:
    def __init__(self, 
                 mass: float = 12.0, 
                 torque_motor: float = 25.0, 
                 wheel_radius: float = 0.08, 
                 incline_angle: float = 25.0, 
                 coeff_friction: float = 0.6, 
                 g: float = 9.81, 
                 sigma_yield: float = 276.0e6,
                 r_min: float = 0.05,
                 r_max: float = 0.15):
        self.mass = mass
        self.torque_motor = torque_motor
        self.wheel_radius = wheel_radius
        self.incline_angle = incline_angle
        self.coeff_friction = coeff_friction
        self.g = g
        self.sigma_yield = sigma_yield
        self.r_min = r_min
        self.r_max = r_max

    def _symbolic_analysis(self):
        r, m, tau, theta, mu, g_acc, sigma_y = sp.symbols('r m tau theta mu g_acc sigma_y', positive=True, real=True)
        
        theta_rad = theta * sp.pi / 180.0
        
        f_trac = tau / r
        required_force = m * g_acc * sp.sin(theta_rad)
        normal_force = m * g_acc * sp.cos(theta_rad)
        f_fric_max = mu * normal_force
        
        shear_stress_wheel = (16 * tau) / (sp.pi * (2 * r)**3)
        
        opt_expr = tau / r
        
        return {
            'r': r, 'm': m, 'tau': tau, 'theta': theta, 'mu': mu, 'g_acc': g_acc, 'sigma_y': sigma_y,
            'f_trac': f_trac,
            'required_force': required_force,
            'normal_force': normal_force,
            'f_fric_max': f_fric_max,
            'shear_stress_wheel': shear_stress_wheel,
            'opt_expr': opt_expr
        }

    def _calculate_optimal_radius(self, syms):
        r = syms['r']
        tau = syms['tau']
        sigma_y = syms['sigma_y']
        
        shear_stress_eq = syms['shear_stress_wheel']
        r_stress_sol = sp.solve(sp.Eq(shear_stress_eq, sigma_y), r)
        
        if r_stress_sol:
            r_min_material = float(r_stress_sol[0].evalf(subs={tau: self.torque_motor, sigma_y: self.sigma_yield}))
        else:
            r_min_material = self.r_min
            
        r_optimal = max(self.r_min, min(self.r_max, r_min_material))
        return r_optimal

    def solve(self) -> dict[str, float]:
        syms = self._symbolic_analysis()
        
        theta_rad_val = np.radians(self.incline_angle)
        
        f_trac_val = self.torque_motor / self.wheel_radius
        required_force_val = self.mass * self.g * np.sin(theta_rad_val)
        normal_force_val = self.mass * self.g * np.cos(theta_rad_val)
        f_fric_max_val = self.coeff_friction * normal_force_val
        
        shear_stress_val = (16 * self.torque_motor) / (np.pi * (2 * self.wheel_radius)**3)
        
        can_ascend_force = f_trac_val >= required_force_val
        can_ascend_traction = f_trac_val <= f_fric_max_val
        can_ascend_material = shear_stress_val <= self.sigma_yield
        
        is_able_to_climb = float(can_ascend_force and can_ascend_traction and can_ascend_material)
        
        optimal_radius_val = self._calculated_optimal_radius = self._calculate_optimal_radius(syms)
        
        results = {
            "f_trac_n": float(f_trac_val),
            "required_force_n": float(required_force_val),
            "normal_force_n": float(normal_force_val),
            "f_fric_max_n": float(f_fric_max_val),
            "shear_stress_wheel_pa": float(shear_stress_val),
            "yield_strength_pa": float(self.sigma_yield),
            "optimal_wheel_radius_m": float(optimal_radius_val),
            "is_able_to_climb": float(is_able_to_climb)
        }
        
        return results

if __name__ == '__main__':
    solver = Solver()
    results = solver.solve()
    print("Solver Results:")
    for key, value in results.items():
        print(f"  {key}: {value}")