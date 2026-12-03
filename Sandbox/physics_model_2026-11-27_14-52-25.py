import numpy as np
import sympy as sp
from scipy.optimize import minimize_scalar

class Solver:
    def __init__(
        self,
        launch_speed: float = 20.0,
        launch_angle: float = 45.0,
        wind_speed: float = 5.0,
        launch_height: float = 0.0,
        projectile_mass: float = 0.145,
        drag_coefficient: float = 0.47,
        cross_sectional_area: float = 0.005,
        g: float = 9.81,
        air_density: float = 1.225
    ):
        self.launch_speed = launch_speed
        self.launch_angle = launch_angle
        self.wind_speed = wind_speed
        self.launch_height = launch_height
        self.projectile_mass = projectile_mass
        self.drag_coefficient = drag_coefficient
        self.cross_sectional_area = cross_sectional_area
        self.g = g
        self.air_density = air_density

    def _compute_range_for_angle(self, angle_deg: float) -> float:
        theta = np.radians(angle_deg)
        v0 = self.launch_speed
        h0 = self.launch_height
        m = self.projectile_mass
        Cd = self.drag_coefficient
        rho = self.air_density
        A = self.cross_sectional_area
        g = self.g
        v_w = self.wind_speed

        beta = (Cd * rho * A) / (2.0 * m)
        dt = 0.001
        
        x = 0.0
        y = h0
        vx = v0 * np.cos(theta)
        vy = v0 * np.sin(theta)
        
        t = 0.0
        max_steps = 100000
        for _ in range(max_steps):
            if y < 0:
                break
            v = np.sqrt(vx**2 + vy**2)
            dvx_dt = -beta * v * vx
            dvy_dt = -g - beta * v * vy
            
            vx += dvx_dt * dt
            vy += dvy_dt * dt
            x += (vx + v_w) * dt
            y += vy * dt
            t += dt
            
            if y <= 0:
                # Linear interpolation back to y=0
                y_prev = y - vy * dt
                if vy != 0:
                    fraction = -y_prev / (y - y_prev)
                    x_final = x - (vx + v_w) * dt + fraction * ((vx + v_w) * dt)
                    return max(0.0, x_final)
                break
                
        return max(0.0, x)

    def _find_optimal_angle(self) -> float:
        res = minimize_scalar(
            lambda ang: -self._compute_range_for_angle(ang),
            bounds=(0.1, 89.9),
            method='bounded'
        )
        return float(res.x)

    def solve(self) -> dict:
        range_candidate = self._compute_range_for_angle(self.launch_angle)
        optimal_angle = self._find_optimal_angle()
        range_optimal = self._compute_range_for_angle(optimal_angle)
        
        is_optimal = np.isclose(self.launch_angle, optimal_angle, atol=0.5)
        
        return {
            "candidate_angle": f"{self.launch_angle} deg",
            "candidate_range": f"{range_candidate:.4f} m",
            "optimal_angle": f"{optimal_angle:.2f} deg",
            "optimal_range": f"{range_optimal:.4f} m",
            "is_45_deg_optimal": is_optimal
        }

if __name__ == '__main__':
    solver = Solver(
        launch_speed=25.0,
        launch_angle=45.0,
        wind_speed=5.0,
        launch_height=0.0,
        projectile_mass=0.2,
        drag_coefficient=0.47,
        cross_sectional_area=0.01
    )
    result = solver.solve()
    print("Projectile Range Analysis Results:")
    for key, val in result.items():
        print(f"{key}: {val}")