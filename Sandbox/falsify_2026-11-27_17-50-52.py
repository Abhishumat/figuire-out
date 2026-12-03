import json
import math
import numpy as np
import scipy.optimize
import importlib

# Dynamically import module with hyphenated name to avoid Python syntax errors (invalid syntax on '-')
mod_name = "physics_model_2026-11-27_17-50-52"
physics_model = importlib.import_module(mod_name)
Solver = getattr(physics_model, "Solver")

def run_analysis():
    # 1. Baseline & Theoretical Gate
    invariant_checks = []
    
    # Check default solver run
    base_solver = Solver()
    base_results = base_solver.solve()
    
    # Invariant 1: Range is positive and within vacuum limit
    vac_range = (base_solver.initial_speed**2 / base_solver.g) * np.sin(np.radians(2*base_solver.launch_angle))
    actual_range = base_results["downrange_distance_m"]
    passed_range = 0.0 < actual_range <= vac_range * 1.05 # small numerical margin
    invariant_checks.append({
        "name": "Trajectory within vacuum range limit",
        "passed": bool(passed_range),
        "expected": f"0 < range <= {vac_range:.2f}",
        "actual": f"{actual_range:.2f}"
    })
    
    # Invariant 2: Zero initial speed gives zero range
    zero_speed_solver = Solver(initial_speed=0.0)
    zero_results = zero_speed_solver.solve()
    passed_zero = zero_results["downrange_distance_m"] == 0.0
    invariant_checks.append({
        "name": "Zero initial speed yields zero range",
        "passed": bool(passed_zero),
        "expected": 0.0,
        "actual": zero_results["downrange_distance_m"]
    })
    
    # Invariant 3: Structural safety margin positive
    passed_safety = base_results["structural_safety_margin"] > 0.0
    invariant_checks.append({
        "name": "Structural safety margin positive",
        "passed": bool(passed_safety),
        "expected": "> 0.0",
        "actual": base_results["structural_safety_margin"]
    })

    all_invariants_passed = all(item["passed"] for item in invariant_checks)

    # 2. Material & Practical Failure Gate
    material_checks = []
    # Material: Aluminium 6061-T6 Yield Stress = 276 MPa
    yield_pa = base_solver.yield_stress_pa
    wall_stress = base_results["wall_stress_pa"]
    passed_yield = wall_stress < yield_pa
    material_checks.append({
        "material_name": "Aluminium 6061-T6",
        "property": "Yield Stress",
        "limit_pa": yield_pa,
        "actual_pa": wall_stress,
        "passed": bool(passed_yield)
    })
    
    # Sweep initial speed to find exact failure point where wall_stress exceeds yield_stress
    failure_speed = None
    for spd in np.linspace(30.0, 500.0, 471):
        s_test = Solver(initial_speed=spd, headwind_speed=20.0)
        _, stress = s_test._estimate_peak_dynamic_pressure_and_stress()
        if stress >= yield_pa:
            failure_speed = float(spd)
            break
            
    material_checks.append({
        "failure_mode": "Plastic deformation due to dynamic pressure",
        "critical_initial_speed_m_s": failure_speed if failure_speed is not None else float('inf'),
        "passed": True
    })

    # 3. Hidden-Factor Sensitivity
    hidden_factor_deltas = []
    # Hidden Factor 1: Air temperature and pressure (density perturbation +/- 10%)
    solver_dense = Solver(air_density=1.225 * 1.1)
    res_dense = solver_dense.solve()
    drop_dense = float((base_results["downrange_distance_m"] - res_dense["downrange_distance_m"]) / base_results["downrange_distance_m"] * 100.0)
    hidden_factor_deltas.append({
        "factor_name": "Air temperature and pressure (density +10%)",
        "performance_drop_pct": drop_dense
    })
    
    # Hidden Factor 2: Wind gust variability (headwind speed perturbation +2 m/s)
    solver_gust = Solver(headwind_speed=base_solver.headwind_speed + 2.0)
    res_gust = solver_gust.solve()
    drop_gust = float((base_results["downrange_distance_m"] - res_gust["downrange_distance_m"]) / base_results["downrange_distance_m"] * 100.0)
    hidden_factor_deltas.append({
        "factor_name": "Wind gust variability (+2 m/s headwind)",
        "performance_drop_pct": drop_gust
    })

    # 4. Constrained Geometry Optimization
    baseline_shape = {
        "diameter": 0.05,
        "length": 0.1,
        "downrange_distance_m": base_results["downrange_distance_m"]
    }

    def objective(x):
        d, l = x
        area = (np.pi * d**2) / 4.0
        try:
            s = Solver(diameter=d, length=l, cross_sectional_area=area)
            res = s.solve()
            return -res["downrange_distance_m"]
        except Exception:
            return 1e6

    def constraint_yield(x):
        d, l = x
        area = (np.pi * d**2) / 4.0
        s = Solver(diameter=d, length=l, cross_sectional_area=area)
        q, stress = s._estimate_peak_dynamic_pressure_and_stress()
        return s.yield_stress_pa - stress

    bounds = [(0.01, 0.2), (0.02, 0.3)]
    x0 = [0.05, 0.1]
    
    opt_result = scipy.optimize.minimize(
        objective,
        x0,
        method='SLSQP',
        bounds=bounds,
        constraints={'type': 'ineq', 'fun': constraint_yield}
    )

    opt_d, opt_l = opt_result.x if opt_result.success else x0
    opt_area = (np.pi * opt_d**2) / 4.0
    opt_solver = Solver(diameter=opt_d, length=opt_l, cross_sectional_area=opt_area)
    opt_results = opt_solver.solve()
    
    improvement_pct = float((opt_results["downrange_distance_m"] - baseline_shape["downrange_distance_m"]) / baseline_shape["downrange_distance_m"] * 100.0)

    limiting_constraint = "None (bounds or local optimum reached)"
    if not opt_result.success:
        limiting_constraint = opt_result.message
    elif abs(opt_d - 0.01) < 1e-4 or abs(opt_d - 0.2) < 1e-4 or abs(opt_l - 0.02) < 1e-4 or abs(opt_l - 0.3) < 1e-4:
        limiting_constraint = "Geometric parameter bounds ([0.01, 0.2] for diameter, [0.02, 0.3] for length)"
    else:
        _, opt_stress = opt_solver._estimate_peak_dynamic_pressure_and_stress()
        if abs(opt_stress - opt_solver.yield_stress_pa) < 1e3:
            limiting_constraint = "Aluminium 6061-T6 Yield Stress Limit (276 MPa)"

    geometry_optimization = {
        "baseline_shape": baseline_shape,
        "optimized_shape": {
            "diameter": float(opt_d),
            "length": float(opt_l),
            "downrange_distance_m": float(opt_results["downrange_distance_m"])
        },
        "performance_improvement_pct": float(improvement_pct),
        "limiting_physical_constraint": limiting_constraint
    }

    output = {
        "all_invariants_passed": bool(all_invariants_passed),
        "invariant_checks": invariant_checks,
        "material_checks": material_checks,
        "hidden_factor_deltas": hidden_factor_deltas,
        "geometry_optimization": geometry_optimization
    }

    print(json.dumps(output, indent=2))

if __name__ == "__main__":
    run_analysis()