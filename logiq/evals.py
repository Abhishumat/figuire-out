"""LOGIQ eval runner.

Run ``python evals.py`` for offline routing, schema, and AST-safety checks.
Run ``python evals.py --live`` to also call Gemini with three small science/math cases.
Live evals use GEMINI_API_KEY/GOOGLE_API_KEY and may use API quota.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections.abc import Callable
from typing import Any

from agent import route_task, solve_with_blueprint, validate_blueprint, validate_solution
from graphing import build_expression_graph, validate_expression


def _expect_rejection(expression: str) -> None:
    try:
        validate_expression(expression)
    except ValueError:
        return
    raise AssertionError("unsafe expression was accepted")


def run_offline_evals() -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []

    def record(name: str, check: Callable[[], Any]) -> None:
        try:
            check()
            results.append((name, True, "passed"))
        except Exception as exc:
            results.append((name, False, type(exc).__name__))

    record("quick task routing", lambda: _assert(route_task("What is 2 + 2?")["tier"] == "quick"))
    record(
        "standard task routing",
        lambda: _assert(
            route_task(
                "A block moves down a rough incline at steady speed. Given its mass, incline angle, and friction "
                "coefficient, explain how to find the normal force and friction force, then check whether the "
                "stated motion is consistent with Newton's second law."
            )["tier"]
            == "standard"
        ),
    )
    record("complex task routing", lambda: _assert(route_task("Prove why the result follows, then compare both methods.")["tier"] == "complex"))
    record("valid expression sampling", lambda: _assert(abs(float(build_expression_graph("x**2", [-1, 1]).iloc[120]["y"])) < 1e-12))
    record("supported safe functions", lambda: _assert(len(build_expression_graph("sin(x) + sqrt(abs(x))", [-2, 2])) == 241))
    record("reject imports and calls", lambda: _expect_rejection("__import__('os').system('echo unsafe')"))
    record("reject attribute access", lambda: _expect_rejection("x.__class__"))
    record("reject comprehensions", lambda: _expect_rejection("[x for x in range(3)]"))
    record("reject subscripting", lambda: _expect_rejection("x[0]"))
    record("reject unbounded powers", lambda: _expect_rejection("x**99"))
    record(
        "blueprint schema validation",
        lambda: validate_blueprint({"title": "Solve and check", "steps": ["Identify values", "Apply a relation"], "assumptions": []}),
    )
    record(
        "solution schema validation",
        lambda: validate_solution({
            "summary": "A linear equation.",
            "solution_steps": [{"title": "Isolate x", "reasoning": "Undo the operations.", "equation": "x=6"}],
            "final_answer": "x = 6",
            "key_concepts": [{"name": "Inverse operations", "explanation": "Undo operations in reverse order."}],
            "related_concepts": [],
            "check": "Substitution gives 11.",
        }),
    )
    return results


def _assert(condition: bool) -> None:
    if not condition:
        raise AssertionError("condition was false")


LIVE_CASES: list[dict[str, Any]] = [
    {
        "name": "linear equation",
        "question": "Solve 3x - 7 = 11. State x explicitly.",
        "blueprint": {"title": "Isolate the variable", "steps": ["Move the constant", "Divide by the coefficient", "Check by substitution"], "assumptions": []},
        "matches": lambda text: bool(re.search(r"\bx\s*=\s*6(?:\.0+)?\b", text, re.IGNORECASE)),
    },
    {
        "name": "kinetic energy",
        "question": "Find the kinetic energy of a 1 kg object moving at 2 m/s. Include units.",
        "blueprint": {"title": "Apply kinetic energy", "steps": ["Use one half mass times speed squared", "Substitute values", "Check units"], "assumptions": []},
        "matches": lambda text: bool(re.search(r"\b2(?:\.0+)?\s*(?:j|joules?)\b", text, re.IGNORECASE)),
    },
    {
        "name": "balance water formation",
        "question": "Balance H2 + O2 -> H2O. Include the balanced equation in the final answer.",
        "blueprint": {"title": "Conserve atoms", "steps": ["Count hydrogen and oxygen atoms", "Adjust coefficients", "Recount atoms"], "assumptions": []},
        "matches": lambda text: _has_balanced_water_equation(text),
    },
]


def _has_balanced_water_equation(text: str) -> bool:
    normalized = text.lower()
    for source, target in {"₂": "2", "₃": "3", "₄": "4", "→": "->", "⇒": "->", "⟶": "->"}.items():
        normalized = normalized.replace(source, target)
    normalized = re.sub(r"\s+", "", normalized)
    return "2h2+o2->2h2o" in normalized or "2h2+o2=2h2o" in normalized


def run_live_evals(api_key: str) -> list[tuple[str, bool, str, dict[str, Any] | None]]:
    results = []
    for case in LIVE_CASES:
        try:
            solution, metrics = solve_with_blueprint(
                case["question"], case["blueprint"], api_key, route=route_task(case["question"])
            )
            final_answer = solution.get("final_answer", "")
            passed = bool(case["matches"](final_answer))
            detail = "expected final-answer condition passed" if passed else "final answer missed expected condition"
            results.append((case["name"], passed, detail, metrics))
        except Exception as exc:
            results.append((case["name"], False, type(exc).__name__, None))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Run LOGIQ offline evals and optional live Gemini answer evals.")
    parser.add_argument("--live", action="store_true", help="Also call Gemini on the small science/math eval set.")
    args = parser.parse_args()

    all_passed = True
    offline = run_offline_evals()
    print("Offline evals")
    for name, passed, detail in offline:
        print(f"{'PASS' if passed else 'FAIL'}  {name}: {detail}")
        all_passed &= passed

    if args.live:
        api_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
        if not api_key:
            print("\nLive evals need GEMINI_API_KEY (or GOOGLE_API_KEY) set in the environment.")
            return 2
        print("\nLive Gemini evals (uses API quota)")
        for name, passed, detail, metrics in run_live_evals(api_key):
            suffix = ""
            if metrics:
                tokens = metrics.get("total_tokens")
                suffix = f" · {metrics.get('latency_ms')} ms · {tokens if tokens is not None else 'unknown'} tokens"
            print(f"{'PASS' if passed else 'FAIL'}  {name}: {detail}{suffix}")
            all_passed &= passed

    count = len(offline) + (len(LIVE_CASES) if args.live else 0)
    print(f"\nResult: {'PASS' if all_passed else 'FAIL'} · {count} evals")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
