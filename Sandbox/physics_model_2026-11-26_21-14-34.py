import numpy as np, sympy as sp, scipy
import numpy as np, sympy as sp, scipy.integrate, scipy.optimize

class Solver:
    def __init__(self, mass: float = 1.0, radius: float = 0.05, drag_coefficient: float = 0.47, muzzle_velocity: float = 20.0, g: float = 9.81, rho: float = 1.225):
        self.mass = mass
        self.radius = radius
        self.drag_coefficient = drag_coefficient
        self.muzzle_velocity = muzzle_velocity
        self.g = g
        self.rho = rho
        self.area = np.pi * radius**2

    def _projectile_ode(self, t: float, state: np.ndarray, v_wind: float) -> list:
        x, y, vx, vy = state
        if y < 0 and vy < 0:
            return [0, 0, 0, 0]
        v_rel_x = vx - v_wind
        v_rel_y = vy
        v_rel = np.sqrt(v_rel_x**2 + v_rel_y**2)
        F_d_x = 0.5 * self.rho * self.drag_coefficient * self.area * v_rel * v_rel_x
        F_d_y = 0.5 * self.rho * self.drag_coefficient * self.area * v_rel * v_rel_y
        dvx_dt = -F_d_x / self.mass
        dvy_dt = -self.g - (F_d_y / self.mass)
        return [vx, vy, dvx_dt, dvy_dt]

    def _calculate_range(self, angle_deg: float, v_wind: float) -> float:
        theta = np.radians(angle_deg)
        vx0 = self.muzzle_velocity * np.cos(theta)
        vy0 = self.muzzle_velocity * np.sin(theta)
        state0 = [0.0, 0.0, vx0, vy0]
        
        def hit_ground(t, state, vw):
            return state[1]
        hit_ground.terminal = True
        hit_ground.direction = -1

        t_max = 100.0
        sol = scipy.integrate.solve_ivp(
            self._projectile_ode, 
            [0, t_max], 
            state0, 
            args=(v_wind,), 
            events=hit_ground, 
            dense_output=True,
            max_step=0.01
        )
        if sol.t_events[0].size > 0:
            t_impact = sol.t_events[0][0]
            state_impact = sol.sol(t_impact)
            return state_impact[0]
        return 0.0

    def _objective_angle(self, angle: float, v_wind: float) -> float:
        return -self._calculate_range(angle, v_wind)

    def _find_optimal_angle(self, v_wind: float) -> float:
        res = scipy.optimize.minimize_scalar(
            self._objective_angle, 
            bounds=(10.0, 60.0), 
            args=(v_wind,), 
            method='bounded'
        )
        return res.x

    def solve(self) -> dict:
        v_winds = np.linspace(-10.0, 15.0, 51)
        optimal_angles = []
        for vw in v_winds:
            opt_ang = self._find_optimal_angle(vw)
            optimal_angles.append(opt_ang)
        
        optimal_angles = np.array(optimal_angles)
        diff = np.abs(optimal_angles - 30.0)
        idx = np.argmin(diff)
        critical_wind_speed = v_winds[idx]

        return {
            "critical_wind_speed": critical_wind_speed,
            "unit": "m/s"
        }

if __name__ == '__main__':
    solver = Solver()
    result = solver.solve()
    print(f"Critical Wind Speed: {result['critical_wind_speed']} {result['unit']}")