"""Safe graph sampling helpers for LOGIQ's demo and future AI graph specs.

Future model output should select a known ``kind`` and numeric x-range here.
Never evaluate an arbitrary expression or execute model-generated Python.
"""

from __future__ import annotations

from math import exp, isfinite, sin
from typing import Any

import pandas as pd


GRAPH_FUNCTIONS = {
    "quadratic": ("y = x²", lambda x: x * x),
    "sine": ("y = sin(x)", sin),
    "exponential_decay": ("y = e⁻⁰·⁴ˣ", lambda x: exp(-0.4 * x)),
}


def build_graph_data(spec: dict[str, Any], sample_count: int = 241) -> pd.DataFrame:
    """Sample an allow-listed demo graph spec into x/y data for ``st.line_chart``."""
    kind = spec.get("kind", "quadratic")
    if not isinstance(kind, str) or kind not in GRAPH_FUNCTIONS:
        raise ValueError(f"Unsupported graph kind: {kind}")

    bounds = spec.get("x_range", [-8.0, 8.0])
    if not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
        raise ValueError("x_range must contain a minimum and maximum.")
    x_min, x_max = float(bounds[0]), float(bounds[1])
    if not isfinite(x_min) or not isfinite(x_max) or abs(x_min) > 50 or abs(x_max) > 50:
        raise ValueError("The x-axis range must be finite and between -50 and 50.")
    if not x_min < x_max:
        raise ValueError("The x-axis minimum must be less than its maximum.")
    if not 2 <= sample_count <= 1000:
        raise ValueError("sample_count must be between 2 and 1000.")

    _, function = GRAPH_FUNCTIONS[kind]
    step = (x_max - x_min) / (sample_count - 1)
    x_values = [x_min + index * step for index in range(sample_count)]
    y_values = [function(x_value) for x_value in x_values]
    return pd.DataFrame({"x": x_values, "y": y_values})
