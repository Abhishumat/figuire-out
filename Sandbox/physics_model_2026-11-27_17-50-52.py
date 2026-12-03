import numpy as np
import scipy.integrate
import sympy as sp

class Solver:
    def __init__(
        self,
        mass: float = 0.145,
        initial_speed: float = 30.0,
        launch_angle: float = 25.0,
        headwind_speed: float = 5.0,
        air_density: float = 1.225,
        drag_coefficient: float = 0.47,
        cross_sectional_area: float = 0.0019634954084936208,
        g: float = 9.80665,
        pi: float = 3.141592653589793,
        diameter: float = 0.05,
        length: float = 0.1,
        yield_stress_pa: float = 276.0e6
    ):
        self.mass = float(mass)
        self.initial_speed = float(initial_speed)
        self.launch_angle = float(launch_angle)
        self.headwind_speed = float(headwind_speed)
        self.air_density = float(air_density)
        self.drag_coefficient = float(drag_coefficient)
        self.cross_sectional_area = float(cross_sectional_area)
        self.g = float(g)
        self.pi = float(pi)
        self.diameter = float(diameter)
        self.length = float(length)
        self.yield_stress_pa = float(yield_stress_pa)

    def _validate_inputs(self) -> None:
        if not (0.0 < self.launch_angle < 90.0):
            raise ValueError("Launch angle must be between 0 and 90 degrees.")
        if self.headwind_speed < -self.initial_speed:
            raise ValueError("Headwind speed is too extreme (tailwind greater than initial speed or invalid).")

    def _calculate_trajectory(self, angle_deg: float, headwind: float) -> float:
        theta = np.radians(angle_deg)
        v0_x = self.initial_speed * np.cos(theta)
        v0_y = self.initial_speed * np.sin(theta)

        # State vector: [x, y, vx, vy]
        def derivatives(t, state):
            x, y, vx, vy = state
            # Relative velocity: wind opposes x direction (headwind > 0 means wind is in -x direction)
            v_rel_x = vx - (-headwind)
            v_rel_y = vy
            v_rel_mag = np.sqrt(v_rel_x**2 + v_rel_y**2)

            # Drag acceleration components
            drag_coeff_factor = 0.5 * self.drag_coefficient * self.air_density * self.cross_sectional_area / self.mass
            dvx_dt = -drag_coeff_factor * v_rel_mag * v_rel_x
            dvy_dt = -self.g - drag_coeff_factor * v_rel_mag * v_rel_y

            return [vx, vy, dvx_dt, dvy_dt]

        def ground_event(t, state):
            return state[1] # y position
        ground_event.terminal = True
        ground_event.direction = -1

        t_max = 100.0
        sol = scipy.integrate.solve_ivp(
            derivatives,
            [0, t_max],
            [0.0, 0.0, v0_x, v0_y],
            events=ground_event,
            dense_output=True,
            max_step=0.05
        )

        if sol.t_events[0].size > 0:
            t_impact = sol.t_events[0][0]
            impact_state = sol.sol(t_impact)
            return float(impact_state[0])
        else:
            return 0.0

    def _estimate_peak_dynamic_pressure_and_stress(self) -> tuple[float, float]:
        # Maximum velocity relative to air initially
        v_rel_init = self.initial_speed + self.headwind_speed
        q_dyn = 0.5 * self.air_density * (v_rel_init**2)
        # Approximate surface stress proportional to dynamic pressure and geometry ratio
        estimated_stress = q_dyn * (self.length / self.diameter)
        return q_dyn, estimated_stress

    def solve(self) -> dict[str, float]:
        self._validate_inputs()

        # Calculate range for current launch angle and headwind
        range_current = self._calculate_trajectory(self.launch_angle, self.headwind_speed)

        # Compare with 30 and 45 degrees at the same headwind to check the goal condition
        range_30 = self._calculate_trajectory(30.0, self.headwind_speed)
        range_45 = self._calculate_trajectory(45.0, self.headwind_speed)

        # Find target headwind where 25 deg beats 30 and 45 deg via a simple scan or optimization
        # Here we compute ranges across a sensible headwind sweep to locate crossover
        optimal_headwind_for_goal = self.headwind_speed
        found_crossover = False
        for hw in np.linspace(0.0, 40.0, 81):
            r25 = self._calculate_trajectory(25.0, hw)
            r30 = self._calculate_trajectory(30.0, hw)
            r45 = self._calculate_trajectory(45.0, hw)
            if r25 > r30 and r25 > r45:
                optimal_headwind_for_goal = hw
                found_crossover = True
                break

        q_dyn, wall_stress = self._estimate_peak_dynamic_pressure_and_stress()

        results = {
            "downrange_distance_m": float(range_current),
            "range_comparison_30deg_m": float(range_30),
            "range_comparison_45deg_m": float(range_45),
            "target_headwind_for_goal_m_s": float(optimal_headwind_for_goal),
            "peak_dynamic_pressure_pa": float(q_dyn),
            "wall_stress_pa": float(wall_stress),
            "yield_stress_limit_pa": float(self.yield_stress_pa),
            "structural_safety_margin": float(self.yield_stress_pa / max(wall_stress, 1.0))
        }

        return results

if __name__ == '__main__':
    solver = Solver()
    output = solver.solve()
    print("Solver Results:")
    for key, val in output.items():
        print(f"  {key}: {val}")