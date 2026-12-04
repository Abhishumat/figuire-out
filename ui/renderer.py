# ui/renderer.py
from __future__ import annotations

from typing import Any
import streamlit as st

class ArtifactRenderer:
    """Renders backend Orchestrator run_artifact dictionaries cleanly."""

    @staticmethod
    def render(artifact: dict[str, Any], on_resume_key: str | None = None) -> bool:
        """Renders artifact; returns True if the user clicked 'Resume from failed stage'."""
        resume_clicked = False

        # Compact Telemetry Strip
        trace = artifact.get("model_trace", [])
        if trace:
            total_ms = sum(s.get("latency_ms", 0) for s in trace)
            total_tok = sum(s.get("tokens", {}).get("total", 0) for s in trace)
            models = ", ".join(dict.fromkeys(s.get("model_used", "").split(":")[-1] for s in trace))
            st.caption(f"⏱ {total_ms / 1000:.1f}s · 🔤 {total_tok:,} tokens · 🤖 {models}")

        if artifact.get("report"):
            st.markdown(artifact["report"])
        elif artifact.get("output"):
            st.warning(str(artifact["output"]))

        # Show Resume button if pipeline stopped mid-stage and has a checkpoint file
        if artifact.get("stage_failed_at") and artifact.get("history_file") and on_resume_key:
            st.info(f"Stopped at **{artifact['stage_failed_at']}**. Completed stages: `{artifact.get('completed_stages', [])}`")
            resume_clicked = st.button("↻ Resume from failed stage", key=on_resume_key, type="primary")

        tab_out, tab_falsify, tab_bp, tab_code, tab_trace = st.tabs(
            ["Simulation Output", "Falsification & Shape", "Blueprint", "Solver Code", "Model & Sources"]
        )

        with tab_out:
            if artifact.get("execution_success"):
                st.success("Baseline Solver execution succeeded.")
            else:
                st.error(f"Stopped / Failed at: {artifact.get('stage_failed_at', 'Unknown')}")
            if artifact.get("output"):
                st.code(str(artifact["output"]), language="text")

        with tab_falsify:
            fdata = artifact.get("falsification_data")
            if not fdata:
                st.caption("No falsification data recorded for this run.")
            else:
                st.success("All physical invariant checks passed.") if fdata.get("all_invariants_passed") else st.error("Physical invariant checks failed.")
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
            if not trace:
                st.caption("No trace recorded.")
            for entry in trace:
                badge = "Fallback" if entry.get("fallback_triggered") else "Primary"
                tok = entry.get("tokens", {}).get("total", 0)
                ms = entry.get("latency_ms", 0)
                st.markdown(f"**{entry['step']}** — `{entry['model_used']}` (`{entry.get('key_used', '')}`, {badge}, {ms}ms, {tok} tok)")
                if entry.get("failed_attempts"):
                    st.caption("Skipped: " + " | ".join(entry["failed_attempts"]))
                for url in entry.get("grounding_sources", []):
                    st.markdown(f"- {url}")

        return resume_clicked