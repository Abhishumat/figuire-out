import streamlit as st

# 1. Add a title and some text
st.title("Figure out Web UI")
st.write("Welcome to Figure out Web UI! Enter your hypothesis and let the AI generate a solution for you.")

import inspect
# from turtle import st
# Import your backend classes from your file
# from agent_backend import Orchestrator 

st.set_page_config(page_title="Agentic Physics AI", layout="wide")

# Initialize session state for chat history and execution results
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Hello! Describe your physics problem."}]
if "ui_metadata" not in st.session_state:
    st.session_state.ui_metadata = None
if "latest_code" not in st.session_state:
    st.session_state.latest_code = ""

# --- UI LAYOUT: SPLIT SCREEN ---
chat_col, workspace_col = st.columns([1, 1])

# === LEFT COLUMN: THE CHAT INTERFACE ===
with chat_col:
    st.header("💬 Physics Agent Chat")
    
    # Display chat messages from history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat input
    if prompt := st.chat_input("E.g., Calculate terminal velocity..."):
        # 1. Display user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # 2. Trigger the Agent (Mocking the Orchestrator here)
        with st.chat_message("assistant"):
            with st.spinner("Reasoning & Coding..."):
                # orchestrator = Orchestrator()
                # result = orchestrator.solve(prompt)
                
                # Mock result for demonstration
                response_text = "I have generated the `Solver` class for your problem."
                st.markdown(response_text)
                st.session_state.messages.append({"role": "assistant", "content": response_text})
                
                # Assuming your backend returned the generated code and metadata
                # st.session_state.ui_metadata = result["metadata"]
                # st.session_state.latest_code = result["code"]

# === RIGHT COLUMN: THE EXECUTION WORKSPACE ===
with workspace_col:
    st.header("⚙️ Execution Workspace")
    
    if st.session_state.ui_metadata or st.session_state.latest_code:
        st.subheader("Generated Python Code")
        with st.expander("View AI Code", expanded=False):
            st.code(st.session_state.latest_code, language="python")
            
        st.subheader("Dynamic Parameters")
        st.info("These sliders are auto-generated from the agent's Python function signature.")
        
        # Form to submit dynamic variables
        with st.form("execution_form"):
            input_values = {}
            
            # Auto-generate Streamlit sliders based on the AI's metadata
            # (Extracted via the inspect module on the backend)
            # Example metadata format simulated here
            mock_metadata = {
                "mass": {"type": "float", "default": 1.0, "is_constant": False},
                "gravity": {"type": "float", "default": 9.81, "is_constant": True}
            }
            
            for param, data in mock_metadata.items():
                if data["is_constant"]:
                    input_values[param] = st.number_input(f"{param.capitalize()} (Constant)", value=data["default"], disabled=True)
                else:
                    input_values[param] = st.number_input(f"{param.capitalize()}", value=data["default"])
            
            submit = st.form_submit_button("Run Simulation")
            
            if submit:
                st.success("Execution Result:")
                # Here you would pass 'input_values' back to your instantiated Class to run compute()
                # For symbolic math, you can render the LaTeX string:
                st.latex(r"\frac{p^{2}}{2 m}") # Example render
    else:
        st.write("Awaiting agent execution...")