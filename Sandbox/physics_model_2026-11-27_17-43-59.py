import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import root_scalar

class Solver:
    def __init__(
        self,
        mass: float = 0.5,
        initial_speed: float = 25.0,
        launch_angle_1: float = 30.0,
        launch_angle_2: float = 45.0,
        gravitational_acceleration: float = 9.81,
        air_density: float = 1.225,
        drag_coefficient: float = 0.47,
        cross_sectional_area: float = 0.007854,
        headwind_speed: float = 0.0,
        diameter: float = 0.1
    ):
        self.mass = float(mass)
        self.initial_speed = float(initial_speed)
        self.launch_angle_1 = float(launch_angle_1)
        self.launch_angle_2 = float(launch_angle_2)
        self.gravitational_acceleration = float(gravitational_acceleration)
        self.air_density = float(air_density)
        self.drag_coefficient = float(drag_coefficient)
        self.cross_sectional_area = float(cross_sectional_area)
        self.headwind_speed = float(headwind_speed)
        self.diameter = float(diameter)
        
        if self.cross_sectional_area == 0.007854 and self.diameter != 0.1:
            self.cross_sectional_area = np.pi * (self.diameter / 2.0)**2

    def _calculate_range(self, angle_deg: float, u: float) -> float:
        theta = np.radians(angle_deg)
        v0_x = self.initial_speed * np.cos(theta)
        v0_y = self.initial_speed * np.sin(theta)
        
        def derivatives(t, state):
            x, y, vx, vy = state
            v_rel_x = vx + u
            v_rel_y = vy
            v_rel_mag = np.sqrt(v_rel_x**2 + v_rel_y**2)
            
            coeff = 0.5 * self.air_density * self.drag_coefficient * self.cross_sectional_area / self.mass
            dvx_dt = -coeff * v_rel_mag * v_rel_x
            dvy_dt = -self.gravitational_acceleration - coeff * v_rel_mag * v_rel_y
            
            return [vx, vy, dvx_dt, dvy_dt]

        def hit_ground(t, state):
            return state[1]
        hit_ground.terminal = True
        hit_ground.direction = -1

        t_max = 100.0
        sol = solve_ivp(
            derivatives,
            [0, t_max],
            [0.0, 0.0, v0_x, v0_y],
            events=hit_ground,
            dense_output=True,
            max_step=0.01
        )
        
        if sol.t_events[0].size > 0:
            t_impact = sol.t_events[0][0]
            x_impact = sol.sol(t_impact)[0]
            return float(x_impact)
        else:
            return float(sol.y[0, -1])

    def _range_difference(self, u: float) -> float:
        r1 = self._calculate_range(self.launch_angle_1, u)
        r2 = self._calculate_range(self.launch_angle_2, u)
        return r1 - r2

    def solve(self) -> dict[str, float]:
        u_min = 0.0
        u_max = self.initial_speed * 0.9
        
        try:
            res = root_scalar(self._range_difference, bracket=[u_min, u_max], method='brentq')
            critical_headwind_speed_m_s = float(res.root)
        except Exception:
            critical_headwind_speed_m_s = 0.0

        range_30_m = self._calculate_range(self.launch_angle_1, critical_headwind_speed_m_s)
        range_45_m = self._calculate_range(self.launch_angle_2, critical_headwind_speed_m_s)
        
        max_initial_vx_30 = self.initial_speed * np.cos(np.radians(self.launch_angle_1))
        is_sub_critical_headwind = 1.0 if critical_headwind_speed_m_s < max_initial_vx_30 else 0.0

        return {
            "critical_headwind_speed_m_s": critical_headwind_speed_m_s,
            "range_at_30_deg_m": range_30_m,
            "range_at_45_deg_m": range_45_m,
            "is_sub_critical_headwind_indicator": is_sub_critical_headwind,
            "mass_kg": self.mass,
            "initial_speed_m_s": self.initial_speed,
            "air_density_kg_m3": self.air_density
        }

if __name__ == '__main__':
    solver = Solver()
    results = solver.solve()
    print("Optimization Results:")
    for key, value in results.items():
        print(f"  {key}: {value}")