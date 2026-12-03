"""Preset and AST-guarded math graph sampling for LOGIQ.

Graph expressions are interpreted through a strict node allow-list. Never run model- or user-supplied Python.
"""

from __future__ import annotations

import ast
import operator
from math import cos, exp, isfinite, log, sin, sqrt, tan
from typing import Any

import pandas as pd


GRAPH_FUNCTIONS = {
    "quadratic": ("y = x²", lambda x: x * x),
    "sine": ("y = sin(x)", sin),
    "exponential_decay": ("y = e⁻⁰·⁴ˣ", lambda x: exp(-0.4 * x)),
}

_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_SAFE_FUNCTIONS = {"sin": sin, "cos": cos, "tan": tan, "exp": exp, "log": log, "sqrt": sqrt, "abs": abs}
_MAX_AST_NODES = 64
_MAX_AST_DEPTH = 12
_MAX_POWER = 12
_MAX_ABS_RESULT = 1e12


def validate_expression(expression: str) -> ast.Expression:
    """Parse a small math expression; reject Python features outside the math grammar."""
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 240:
        raise ValueError("Enter a math expression of 1–240 characters.")
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError) as exc:
        raise ValueError("That expression is not valid math syntax.") from exc
    nodes = list(ast.walk(tree))
    if len(nodes) > _MAX_AST_NODES:
        raise ValueError("That expression is too long to graph safely.")
    if any(not isinstance(node, (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Name, ast.Call,
                                ast.Load, *tuple(_BINARY_OPERATORS), *tuple(_UNARY_OPERATORS))) for node in nodes):
        raise ValueError("Only arithmetic, x, and the supported math functions are allowed.")

    def inspect(node: ast.AST, depth: int = 0) -> None:
        if depth > _MAX_AST_DEPTH:
            raise ValueError("That expression is nested too deeply.")
        if isinstance(node, ast.Expression):
            inspect(node.body, depth + 1)
        elif isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise ValueError("Only numeric constants are allowed.")
            try:
                numeric_value = float(node.value)
            except (OverflowError, ValueError) as exc:
                raise ValueError("Constants must be finite and no greater than 1,000,000 in magnitude.") from exc
            if not isfinite(numeric_value) or abs(numeric_value) > 1e6:
                raise ValueError("Constants must be finite and no greater than 1,000,000 in magnitude.")
        elif isinstance(node, ast.Name):
            if node.id != "x" and node.id not in _SAFE_FUNCTIONS:
                raise ValueError(f"'{node.id}' is not an allowed name. Use x or a supported math function.")
        elif isinstance(node, ast.BinOp):
            if type(node.op) not in _BINARY_OPERATORS:
                raise ValueError("That arithmetic operator is not supported.")
            inspect(node.left, depth + 1)
            inspect(node.right, depth + 1)
            if isinstance(node.op, ast.Pow) and not isinstance(node.right, ast.Constant):
                raise ValueError("Use a numeric constant for the exponent, such as x**2 or x**0.5.")
            if isinstance(node.op, ast.Pow) and abs(float(node.right.value)) > _MAX_POWER:
                raise ValueError(f"Powers must be between -{_MAX_POWER} and {_MAX_POWER}.")
        elif isinstance(node, ast.UnaryOp):
            if type(node.op) not in _UNARY_OPERATORS:
                raise ValueError("That unary operator is not supported.")
            inspect(node.operand, depth + 1)
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _SAFE_FUNCTIONS:
                raise ValueError("Only sin, cos, tan, exp, log, sqrt, and abs calls are allowed.")
            if len(node.args) != 1 or node.keywords:
                raise ValueError("Use one argument in each math function call.")
            inspect(node.args[0], depth + 1)
        elif not isinstance(node, ast.Load):
            raise ValueError("That Python syntax is not allowed in a graph expression.")

    inspect(tree)
    return tree


def _evaluate(node: ast.AST, x_value: float) -> float:
    if isinstance(node, ast.Expression):
        return _evaluate(node.body, x_value)
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        if node.id == "x":
            return x_value
        raise ValueError("A math function must be called with parentheses.")
    if isinstance(node, ast.UnaryOp):
        return float(_UNARY_OPERATORS[type(node.op)](_evaluate(node.operand, x_value)))
    if isinstance(node, ast.BinOp):
        left = _evaluate(node.left, x_value)
        right = _evaluate(node.right, x_value)
        if isinstance(node.op, ast.Pow) and abs(right) > _MAX_POWER:
            raise ValueError(f"Powers must be between -{_MAX_POWER} and {_MAX_POWER}.")
        return float(_BINARY_OPERATORS[type(node.op)](left, right))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        argument = _evaluate(node.args[0], x_value)
        return float(_SAFE_FUNCTIONS[node.func.id](argument))
    raise ValueError("That expression contains unsupported syntax.")


def build_expression_graph(expression: str, x_range: list[float] | tuple[float, float], sample_count: int = 241) -> pd.DataFrame:
    """Safely sample a math expression without calling eval, exec, or compile."""
    tree = validate_expression(expression)
    x_min, x_max = _validated_range(x_range, sample_count)
    step = (x_max - x_min) / (sample_count - 1)
    x_values = [x_min + index * step for index in range(sample_count)]
    y_values: list[float] = []
    for x_value in x_values:
        try:
            y_value = _evaluate(tree, x_value)
        except (ArithmeticError, OverflowError, TypeError, ValueError) as exc:
            raise ValueError("The expression is undefined for this x-range. Try a smaller range or another expression.") from exc
        if not isfinite(y_value) or abs(y_value) > _MAX_ABS_RESULT:
            raise ValueError("The expression grows too large to display safely in this x-range.")
        y_values.append(y_value)
    return pd.DataFrame({"x": x_values, "y": y_values})


def _validated_range(bounds: list[float] | tuple[float, float], sample_count: int) -> tuple[float, float]:
    if not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
        raise ValueError("x_range must contain a minimum and maximum.")
    try:
        x_min, x_max = float(bounds[0]), float(bounds[1])
    except (TypeError, ValueError) as exc:
        raise ValueError("x_range values must be numbers.") from exc
    if not isfinite(x_min) or not isfinite(x_max) or abs(x_min) > 50 or abs(x_max) > 50:
        raise ValueError("The x-axis range must be finite and between -50 and 50.")
    if not x_min < x_max:
        raise ValueError("The x-axis minimum must be less than its maximum.")
    if not isinstance(sample_count, int) or not 2 <= sample_count <= 1000:
        raise ValueError("sample_count must be between 2 and 1000.")
    return x_min, x_max


def build_graph_data(spec: dict[str, Any], sample_count: int = 241) -> pd.DataFrame:
    """Sample an allow-listed demo graph spec into x/y data for ``st.line_chart``."""
    kind = spec.get("kind", "quadratic")
    if not isinstance(kind, str) or kind not in GRAPH_FUNCTIONS:
        raise ValueError(f"Unsupported graph kind: {kind}")

    x_min, x_max = _validated_range(spec.get("x_range", [-8.0, 8.0]), sample_count)

    _, function = GRAPH_FUNCTIONS[kind]
    step = (x_max - x_min) / (sample_count - 1)
    x_values = [x_min + index * step for index in range(sample_count)]
    y_values = [function(x_value) for x_value in x_values]
    return pd.DataFrame({"x": x_values, "y": y_values})
