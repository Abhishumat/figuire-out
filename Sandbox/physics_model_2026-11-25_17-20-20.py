import numpy as np, sympy as sp, scipy
import numpy as np, sympy as sp, scipy.integrate as integrate, scipy.optimize as opt, typing, sys, math

class Solver:
    def __init__(
        self,
        projectile_mass: float,
        drag_coefficient: float,
        cross_sectional_area: float,
        muzzle_velocity: float,
        g: float = 9.81,
        rho: float = 1.225,
    ) -> None:
        self.m = projectile_mass
        self.Cd = drag_coefficient
        self.A = cross_sectional_area
        self.v0 = muzzle_velocity
        self.g = g
        self.rho = rho
        self.k = (self.rho * self.Cd * self.A) / (2 * self.m)  # drag factor

    def _equations(self, t: float, state: typing.List[float], v_wind: float) -> typing.List[float]:
        x, y, vx, vy = state
        v_rel_x = vx - v_wind
        v_rel_y = vy
        v_rel = math.hypot(v_rel_x, v_rel_y)
        ax = -self.k * v_rel * v_rel_x
        ay = -self.g - self.k * v_rel * v_rel_y
        return [vx, vy, ax, ay]

    def _range(self, theta_deg: float, v_wind: float) -> float:
        theta = math.radians(theta_deg)
        vx0 = self.v0 * math.cos(theta)
        vy0 = self.v0 * math.sin(theta)
        sol = integrate.solve_ivp(
            lambda t, y: self._equations(t, y, v_wind),
            [0, 1000],
            [0.0, 0.0, vx0, vy0],
            events=self._hit_ground_event,
            max_step=0.1,
            rtol=1e-8,
            atol=1e-10,
        )
        if sol.t_events[0].size == 0:
            return float('nan')
        return sol.y_events[0][0][0]

    def _hit_ground_event(self, t: float, state: typing.List[float]) -> float:
        return state[1]  # y coordinate
    _hit_ground_event.terminal = True
    _hit_ground_event.direction = -1

    def _d_range_dtheta(self, theta_deg: float, v_wind: float, h: float = 1e-3) -> float:
        r_plus = self._range(theta_deg + h, v_wind)
        r_minus = self._range(theta_deg - h, v_wind)
        return (r_plus - r_minus) / (2 * h)

    def _critical_wind_speed(self) -> float:
        def func(vw):
            return self._d_range_dtheta(30.0, vw)
        # Search within reasonable bounds (-50 m/s tailwind to +50 m/s headwind)
        try:
            sol = opt.root_scalar(func, bracket=[-50.0, 50.0], method='brentq')
            if sol.converged:
                return sol.root
        except ValueError:
            pass
        # Fallback: use secant method with initial guesses
        sol = opt.root_scalar(func, x0=-20.0, x1=20.0, method='secant')
        return sol.root if sol.converged else float('nan')

    def solve(self) -> str:
        crit_wind = self._critical_wind_speed()
        if math.isnan(crit_wind):
            return "Critical wind speed could not be determined within search bounds."
        else:
            return f"Critical wind speed ≈ {crit_wind:.3f} m/s (positive = headwind, negative = tailwind)."

if __name__ == '__main__':
    # Example parameters: 0.02 kg projectile, Cd = 0.5, A = 1e-4 m², muzzle velocity = 100 m/s
    solver = Solver(
        projectile_mass=0.02,
        drag_coefficient=0.5,
        cross_sectional_area=1e-4,
        muzzle_velocity=100.0,
    )
    result = solver.solve()
    print(result)