# 🔬 Figure-Out (LOGIQ) — Computational Skeptic AI Agent

> **"A simulator cannot validate physics that you failed to put into the simulator."**

---

## 1. Why This Exists

Most AI research tools fall into one of two traps:
* **Search/RAG tools** (Perplexity, literature summarizers) only tell you what *other people wrote*—they don't test your specific parameters mathematically.
* **Conversational LLMs** (ChatGPT, Claude) suffer from *sycophancy*—if you ask whether a theoretical thruster or device works, they will happily construct idealized math where the answer is "yes" while ignoring material limits and neglected physics.

**Figure-Out** is built on **Popperian falsification**. Instead of trying to prove a hypothesis right, it builds a deterministic Python model, tries to break it against real-world material limits and neglected factors, optimizes its parameterized geometry, and explicitly separates **what follows from math** from **what remains experimentally unverified**.

---

## 2. What It Does

The agent strictly separates claims into **Three Layers of Truth** and never silently promotes one into another:

1. 📖 **Literature Truth:** Physical constants, theoretical bounds, and material limits grounded via live web search (Google Search / DuckDuckGo fallback).
2. 💻 **Computational Truth:** Deterministic `NumPy` / `SciPy` / `SymPy` simulation results, physical invariant checks, and constrained `scipy.optimize` shape sweeps.
3. 🌍 **Empirical Truth:** Physical reality (lab prototypes, 3D turbulence, hardware tolerances)—explicitly flagged as *unverified* until tested physically.

---

## 3. System Architecture (Built From Scratch in Pure Python)

No LangChain, CrewAI, or heavy agent frameworks—all orchestration, routing, tool calling, sandboxing, and state recovery are custom-built using **Python + Pydantic**:

```text
User Hypothesis
      │
      ▼
[ 1. Reasoner ]       ──► Web Search Grounding + Pydantic BlueprintSchema
      │                   (formulas, material limits, shape bounds, hidden factors)
      ▼
[ 2. Coder ]          ──► Generates parameterized `Solver` class
      │                   (AST syntax + security check ──► self-repairs on error)
      ▼
[ 3. Sandbox ]        ──► Isolated subprocess (AST import allowlist, secret stripping,
      │                   psutil RAM/timeout watchdog)
      ▼
[ 4. Falsifier ]      ──► Imports `Solver`, runs invariant gate, checks material failures,
      │                   perturbs hidden factors, runs scipy.optimize shape optimization
      ▼                   (if physics invariants fail ──► sends back to Coder)
      ▼
[ 5. Reviewer ]       ──► Generates 5-section Epistemic "Reality Boundary" Report
```

### Key Engineering Features Implemented
* **Task-Tier Multi-Provider Routing (`Agent/llm.py`):** Routes `heavy`, `coding`, and `fast` tasks across **Gemini** (`4-hydrogen`, `3.8-flash`, `3.6-flash`, `3.5-flash-lite`), **Groq** (`openai/gpt-oss-120b`, `llama-3.3-70b-versatile`), and **OpenRouter** (`:free`) with per-tier timeouts, `thinking_level` control, multi-key rotation, and `(key, model)` 429 cooldowns.
* **Cross-Provider Web Search (`ddgs` ReAct Tool Loop):** Gemini uses native Google Search Grounding; Groq/OpenRouter fallbacks get a Pydantic-validated `web_search` ReAct tool loop (`WebSearchArgs`) so citations still work during failovers.
* **4-Layer Python-Only Sandbox (`Agent/sandbox.py`):** Static AST module allowlist, dunder-escape blocking (`__class__.__subclasses__`), child-process `.env` secret stripping, and cross-platform `psutil` RAM/timeout enforcement with automatic temp-file pruning.
* **Checkpointed State Recovery (`Agent/main.py`):** Saves stage-by-stage checkpoints to `History/result_history_*.json` so failed runs can resume from the exact failed stage (`resume_file`).
* **Non-Blocking Threaded UI (`ui/`):** Modular class-based Streamlit interface with background worker threads, `@st.fragment` live log streaming, lazy-loaded disk history cache, and a 3-tab Settings panel (Models/Thinking, Multi-Key Manager + Live Telemetry, Sandbox Caps).

---

## 4. Scope & Honest Boundaries

* **In Scope:** 1D/reduced-order analytical and numerical physics models (`numpy`, `scipy`, `sympy`), parametric geometry optimization (`scipy.optimize`), and 1st-order sensitivity perturbations.
* **Out of Scope:** Full 3D CFD/FEA/plasma solvers (ANSYS/COMSOL) and physical hardware testing—unmodeled 3D/empirical effects are surfaced in the final report rather than fabricated.

---

## 5. Project Structure

```text
├── app.py                  # Streamlit entrypoint
├── Agent/
│   ├── main.py             # Orchestrator (5-stage pipeline + checkpoint resume)
│   ├── agent.py            # ResearchAgent prompts (Reasoner, Coder, Falsifier, Reviewer)
│   ├── llm.py              # LLMRouter (tiers, multi-key pools, telemetry, ReAct web search)
│   ├── sandbox.py          # 4-layer AST + psutil execution sandbox
│   └── schemas.py          # Pydantic BlueprintSchema & engineering constraints
├── ui/
│   ├── pages.py            # FigureOutApp (Home, Chat, 3-tab Settings, background worker)
│   ├── state.py            # SessionStateManager (lazy History/ index, .env key pool manager)
│   ├── renderer.py         # ArtifactRenderer (report, telemetry strip, tabs, resume button)
│   └── styles.css          # Dark-lime custom theme
└── .streamlit/config.toml  # Native Streamlit widget theme
```

---

## 6. Setup & Running Locally

### Requirements
* **OS:** Windows 10/11 or Ubuntu 24.04+
* **Python:** 3.11+

### Installation
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install google-genai openai pydantic ddgs psutil numpy sympy scipy streamlit python-dotenv
```

### Configure API Keys
Create a `.env` file in the project root (or configure keys directly inside **Settings → API Keys** in the UI):

```env
GEMINI_API_KEY=AIzaSy...
GROQ_API_KEY=gsk_...
OPENROUTER_API_KEY=sk-or-v1-...
```
*(Supports multiple comma-separated keys per provider via `GEMINI_API_KEYS=key1,key2` or `GEMINI_API_KEY_1..5`.)*

### Launch
```bash
streamlit run app.py
```
Open `http://localhost:8501`.

<details>
<summary>Team Git & SSH Quick Reference (Windows)</summary>

1. Load SSH key: `ssh-add C:/Users/<YOU>/.ssh/id_ed25519`
2. Daily flow:
   ```bash
   git pull
   git checkout <branch>
   git add .
   git commit -m "Meaningful summary"
   git push origin HEAD
   ```
</details>

---

## 7. Milestones & Future Extensions

### Completed (v1.0)
- [x] **Phase 1 — Linear Pipeline:** Structured `BlueprintSchema` → `Solver` generation → `subprocess` execution.
- [x] **Phase 2 — Skeptic & Optimizer:** Adversarial Falsifier (`invariant_checks`, `material_checks`, `hidden_factor_deltas`, `scipy.optimize` shape optimization) + invariant repair gate.
- [x] **Phase 3 — Epistemic UI:** Custom dark-themed Streamlit app with live threaded log streaming, lazy-loaded `History/` sync, and Settings controls.
- [x] **Phase 4 — Production Hardening:**
  - [x] AST security allowlist, secret scrubbing, and `psutil` RAM/timeout caps
  - [x] Task-tier routing, multi-key pools, cooldowns, and ReAct `web_search` fallback
  - [x] Per-key token & latency telemetry (`Logs/key_telemetry.json`)
  - [x] Stage-level checkpointing & resume recovery

### Future Extensions (Next Version)
- [ ] **Automated Evals (`evals.py`):** Batch benchmark runner measuring invariant accuracy & BS-detection rate across 20–30 cases.
- [ ] **Human-in-the-Loop (HITL):** Pause after Step 1 so users can inspect/edit `BlueprintSchema` assumptions before code generation.
- [ ] **Literature & Empirical Connectors:** Semantic Scholar / OpenAlex / arXiv paper ingestion + CSV lab sensor upload for Sim2Real calibration.
- [ ] **Containerized Sandbox:** Swap `Agent/sandbox.py` subprocess execution to Docker/E2B for multi-tenant cloud hosting.

---

## 8. Test Suite (10 Benchmark Prompts)

### Level 1: Baseline Sanity & Invariant Checks
1. **Classic Projectile + Wind:** `At what headwind speed does a 30-degree launch angle beat 45 degrees for a 0.5 kg projectile launched at 25 m/s?`
2. **Rover Climbing Steep Terrain:** `A 12 kg wheeled rover has a total motor torque of 6 Nm and wheel radius of 0.08 m. Can it climb a 25-degree dirt incline, and what wheel radius optimizes hill-climbing capability?`

### Level 2: Material Limits & Shape Optimization
3. **CPU Heatsink Fin Geometry:** `I want to cool a 120 W CPU chip using a 6061-T6 aluminum straight-fin heatsink in natural convection air at 30°C. Optimize the fin height, thickness, and spacing to keep the base below 85°C.`
4. **Hollow vs. Solid Drone Arm:** `Optimize the outer diameter and wall thickness of a 0.35 m hollow 6061-T6 aluminum tubular drone arm carrying a 15 N upward motor thrust at the tip, minimizing mass without yielding or excessive deflection.`
5. **Converging Nozzle Thrust:** `Water flows into a horizontal tapered nozzle at 3 bar gauge pressure and 0.05 m inlet diameter. What exit diameter maximizes reaction thrust, and at what pressure does cavitation or pipe wall stress become a risk?`
6. **High-Current Copper Coil:** `Design a cylindrical copper solenoid coil carrying 80 A DC continuously in still air to maximize magnetic field while staying safely below insulation failure (150°C) and copper melting limits.`

### Level 3: Plausibility, Breakdown & Guardrails
7. **Contoured Ionic Wind Thruster:** `Investigate whether adding a converging-diverging shroud and increasing the radial voltage to 45 kV across a 12 mm emitter-collector gap in air improves an ionic wind thruster's thrust-to-power ratio. Suggest a safer optimal gap and electrode radius.`
8. **High-Altitude Weather Balloon:** `A spherical natural-rubber weather balloon carries a 1.5 kg payload using helium. What initial sea-level radius gets it to 30 km altitude without bursting early, assuming maximum rubber stretch ratio is 5x?`
9. **BS Detector ("Free Energy" Car Turbine):** `If I mount a wind turbine on top of an electric car to charge its battery while driving at 100 km/h in still air, how much net power can I harvest, and what turbine blade radius gives the best net gain?`
10. **Non-Physics Guardrail:** `Why do blue lasers feel metaphorically heavier than poetry on Tuesdays?`

---
*“Don't prove your hypothesis. Try to kill it.”*
