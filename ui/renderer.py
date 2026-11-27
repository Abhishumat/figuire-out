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

        tab_out, tab_bp, tab_code, tab_trace = st.tabs(
            ["Simulation Output", "Blueprint", "Solver Code", "Model & Sources"]
        )

        with tab_out:
            if artifact.get("execution_success"):
                st.success("Sandbox execution succeeded.")
            else:
                st.error(f"Failed at stage: {artifact.get('stage_failed_at', 'Unknown')}")
            if artifact.get("output"):
                st.code(str(artifact["output"]), language="text")

        with tab_bp:
            bp = artifact.get("blueprint")
            if bp:
                st.json(bp)
            else:
                st.caption("No blueprint generated.")

        with tab_code:
            code = artifact.get("code")
            if code:
                st.code(code, language="python")
            else:
                st.caption("No solver code generated.")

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
                if entry.get("grounding_sources"):
                    for url in entry["grounding_sources"]:
                        st.markdown(f"- {url}")