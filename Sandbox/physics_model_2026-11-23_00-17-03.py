import numpy as np, sympy as sp, scipy
import numpy as np, sympy as sp, scipy.integrate, scipy.optimize

class Solver:
    def __init__(self, projectile_mass: float = 1.0, projectile_radius: float = 0.05, drag_coefficient: float = 0.47, initial_velocity: float = 50.0, gravity: float = 9.80665, air_density: float = 1.225) -> None:
        self.m = projectile_mass
        self.r = projectile_radius
        self.C_d = drag_coefficient
        self.v0 = initial_velocity
        self.g = gravity
        self.rho = air_density
        self.A = np.pi * self.r**2

    def _calculate_range(self, v_wind: float, theta_deg: float) -> float:
        theta = np.radians(theta_deg)
        vx0 = self.v0 * np.cos(theta)
        vy0 = self.v0 * np.sin(theta)

        def derivatives(t, y):
            x, vx, y_pos, vy = y
            v_rel = np.sqrt((vx - v_wind)**2 + vy**2)
            dvx_dt = -0.5 * self.rho * self.C_d * self.A / self.m * v_rel * (vx - v_wind)
            dvy_dt = -self.g - 0.5 * self.rho * self.C_d * self.A / self.m * v_rel * vy
            return [vx, dvx_dt, vy, dvy_dt]

        def hit_ground(t, y):
            return y[2]
        hit_ground.terminal = True
        hit_ground.direction = -1

        sol = scipy.integrate.solve_ivp(
            derivatives, [0, 100], [0, vx0, 0, vy0],
            events=hit_ground, rtol=1e-6, atol=1e-8
        )

        if sol.t_events and len(sol.t_events[0]) > 0:
            return sol.y[0, -1]
        return 0.0

    def _objective_wind(self, v_wind: float) -> float:
        dtheta = 0.1
        theta1 = 30.0 - dtheta
        theta2 = 30.0 + dtheta
        r1 = self._calculate_range(v_wind, theta1)
        r2 = self._calculate_range(v_wind, theta2)
        dr_dtheta = (r2 - r1) / (2 * dtheta)
        return dr_dtheta

    def solve(self) -> tuple:
        res = scipy.optimize.root_scalar(self._objective_wind, bracket=[-50.0, 50.0], method='brentq')
        critical_wind_speed = res.root
        return critical_wind_speed, "m/s"

if __name__ == '__main__':
    solver = Solver()
    wind_speed, unit = solver.solve()
    print(f"Critical Wind Speed: {wind_speed:.4f} {unit}")