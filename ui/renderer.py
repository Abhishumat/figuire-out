# ui/renderer.py
from __future__ import annotations

from typing import Any
import streamlit as st


class ArtifactRenderer:
    """Renders backend Orchestrator run_artifact dictionaries cleanly."""

    @staticmethod
    def render(artifact: dict[str, Any]) -> None:
        if artifact.get("report"):
            st.markdown(artifact["report"])
        elif artifact.get("output"):
            st.warning(artifact["output"])

        tab_out, tab_falsify, tab_bp, tab_code, tab_trace = st.tabs(
            ["Simulation Output", "Falsification & Shape", "Blueprint", "Solver Code", "Model & Sources"]
        )

        with tab_out:
            if artifact.get("execution_success"):
                st.success("Baseline Solver execution succeeded.")
            else:
                st.error(f"Failed at stage: {artifact.get('stage_failed_at', 'Unknown')}")
            if artifact.get("output"):
                st.code(str(artifact["output"]), language="text")

        with tab_falsify:
            fdata = artifact.get("falsification_data")
            if not fdata:
                st.caption("No falsification data recorded for this run.")
            else:
                if fdata.get("all_invariants_passed"):
                    st.success("All physical invariant checks passed.")
                else:
                    st.error("One or more physical invariant checks failed.")

                if geom := fdata.get("geometry_optimization"):
                    st.markdown("**Geometry & Shape Optimization**")
                    st.json(geom)
                if mats := fdata.get("material_checks"):
                    st.markdown("**Material & Practical Limit Checks**")
                    st.json(mats)
                if deltas := fdata.get("hidden_factor_deltas"):
                    st.markdown("**Hidden-Factor Perturbations**")
                    st.json(deltas)
                if checks := fdata.get("invariant_checks"):
                    with st.expander("Invariant Check Details"):
                        st.json(checks)
                if fcode := artifact.get("falsification_code"):
                    with st.expander("Falsifier Test Script"):
                        st.code(fcode, language="python")

        with tab_bp:
            bp = artifact.get("blueprint")
            st.json(bp) if bp else st.caption("No blueprint generated.")

        with tab_code:
            code = artifact.get("code")
            st.code(code, language="python") if code else st.caption("No solver code generated.")

        with tab_trace:
            trace = artifact.get("model_trace", [])
            if not trace:
                st.caption("No trace recorded.")
                return
            for entry in trace:
                badge = "Fallback" if entry.get("fallback_triggered") else "Primary"
                st.markdown(f"**{entry['step']}** — `{entry['model_used']}` ({badge})")
                if entry.get("failed_attempts"):
                    st.caption("Skipped: " + " | ".join(entry["failed_attempts"]))
                for url in entry.get("grounding_sources", []):
                    st.markdown(f"- {url}")