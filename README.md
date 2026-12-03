# Figuire-Out : An AI agent

> **"A simulator cannot validate physics that you failed to put into the simulator."**

Most "AI Scientists" suffer from a fatal flaw: they confuse mathematical tautologies with physical reality. If you ask an LLM to prove a theoretical propulsion system works, it will blindly construct a mathematical universe where the answer is "yes," completely ignoring real-world constraints.

**Figuire-out** is an AI agent built on **Popperian falsification**. Instead of trying to *prove* a hypothesis, this agent acts as a computational skeptic. It generates models, actively attempts to find parameter regimes where the model breaks, and explicitly reports the boundary between what is mathematically true and what remains empirically unverified.

## 2. Repository Guidelines

### 2.1 Git setup (Windows, SSH)

1. Install Git and OpenSSH (Server & Client).  
   [Setup guide](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_install_firstuse?tabs=gui&pivots=windows-server-2022#install-openssh-for-windows-server)

2. Generate SSH keys.  
   [GitHub instructions](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent#generating-a-new-ssh-key)

3. Load your private key (replace `YOU` and key name):

   ```powershell
   ssh-add C:/Users/YOU/.ssh/id_ed25519
   ```

4. Add the public key to GitHub: **Settings → SSH and GPG keys → New SSH key**.

5. Clone the repo:

   ```bash
   git clone <ssh_url>
   ```

### 2.2 Daily Git workflow

```bash
git pull                     # sync main
git checkout <branch>        # switch to your work branch
git reset --hard origin/main # optional: align branch with main
# develop features...
git add .
git commit -m "Meaningful summary"
git push origin HEAD
git checkout main            # end-of-week sync
```

---
## 3. System Requirements

| Component            | Version / Notes                            |
|----------------------|--------------------------------------------|
| OS                   | Windows 10 / Ubuntu 24.0.1 (x64) or above  |
| Python               | 3.11 or newer                              |

---

## 4. Installation & Initial Setup

### 4.1 Install prerequisites

1. **Python 3.11+**  
   [Download](https://www.python.org/downloads/windows/) and confirm with `python --version`.

2. **Git (optional)**  
   [Download](https://git-scm.com/download/win); verify via `git --version`.

### 4.2 Python dependencies

```powershell
pip install google-genai openai ddgs psutil numpy sympy scipy streamlit dotenv 
```

> **Note** It is ideal to create a virtual environment when installing dependencies

### 4.3 Configure Your AI API Key

1. **Google Gemini (`GEMINI_API_KEY`)**
   * Go to **[aistudio.google.com](https://aistudio.google.com/)** and sign in with your Google account.
   * Click **Get API key** → **Create API key**.
   * Copy the key (it starts with `AIza...`).

2. **Groq (`GROQ_API_KEY`)** *(Your blazing-fast fallback)*
   * Go to **[console.groq.com](https://console.groq.com/)** and sign up with Google/email.
   * Go to **API Keys** (`console.groq.com/keys`) → **Create API Key**.
   * Give it any name (e.g., `episteme`) and copy the key immediately (it starts with `gsk_...`—you won't be able to view it again once you close the popup).

3. **OpenRouter (`OPENROUTER_API_KEY`)** *(Your safety-net fallback)*
   * Go to **[openrouter.ai](https://openrouter.ai/)** and create a free account.
   * Click your profile icon → **Keys** → **Create Key**.
   * Copy the key (it starts with `sk-or-...`).

In your editor, create a new file named **`.env`** and paste your keys inside like this:

```env
GEMINI_API_KEY=AIzaSyYourActualGeminiKeyHere
GROQ_API_KEY=gsk_YourActualGroqKeyHere
OPENROUTER_API_KEY=sk-or-v1-YourActualOpenRouterKeyHere
```

---

### 4.4 Running the Web Ui Locally
Clone the repo and run
```bash
streamlit run app.py
```
And access it using 
 http://localhost:8501 

## 5. The Core Philosophy: Three Layers of Truth

The agent is strictly programmed to compartmentalize its findings into three categories. It will never silently promote one into another:

1. 📖 **Literature Truth**: What has been claimed or observed by others (papers, known constants).
2. 💻 **Computational Truth**: What can be logically derived from a stated mathematical model (simulations, parameter sweeps).
3. 🌍 **Empirical Truth**: What actually happens in the physical world (hardware tests, real-world constraints).

---

## ✨ Key Capabilities

*   **Hypothesis Formulation**: Translates natural language scientific questions into mathematical constraints.
*   **Autonomous Simulation (Python/SciPy)**: Dynamically generates deterministic Python code to solve differential equations (`scipy.integrate`), perform matrix operations (`numpy`), and run simulations.
*   **Adversarial Falsification Loops**: Once a model succeeds, the agent actively runs parameter sweeps (e.g., Monte Carlo simulations) to find out exactly where and how the system fails or reaches physically impossible states.
*   **The "Reality Boundary" Report**: Outputs a highly structured final analysis detailing what the mathematical model proved, what critical assumptions were made (e.g., "assuming uniform heat distribution"), and what real-world tests are required to bridge the Sim2Real gap.

---

## 🚧 Project Scope & Engineering Constraints

> **Note for Contributors / Team Members:** The innovation of this project is the **AI's epistemic reasoning architecture**, not the complexity of the underlying physics. 

To ensure we build a functional, reliable agent within our API constraints, we are strictly enforcing the following scope:

*   **Physics Complexity**: We are **NOT** building Navier-Stokes fluid dynamics, 3D aerodynamics, or plasma simulators. We are starting with Level-1 foundational physics:
    *   Kinematics with air resistance
    *   1D/2D Heat Transfer (Fourier's Law)
    *   Basic RLC electrical circuits
*   **Execution Environment**: All simulations will rely strictly on standard scientific libraries (`numpy`, `scipy`, `matplotlib`). We are not integrating external enterprise CAD/Physics engines (e.g., ANSYS).
*   **API Limits**: We utilize a hybrid LLM pipeline. High-context planning uses Gemini (Free Tier), while lightweight, rapid validations can run on Groq or local Ollama instances to conserve credits.

---

## 🏗️ System Architecture

The pipeline consists of modular, isolated components. 

```text
User Hypothesis 
      │
      ▼
[ LLM Planner ] ──────▶ Parses assumptions & limits
      │
      ▼
[ Python Sandbox ] ───▶ Generates & executes Scipy/Numpy simulation
      │
      ▼
[ Falsification ] ────▶ Injects edge-case parameters to break the model
      │
      ▼
[ Output Parser ] ────▶ Generates the Reality Boundary Report
```

---

## 🗺️ Roadmap & Milestones

### Phase 1: The Linear Pipeline
- [✅] Connect LLM API to a secure Python execution sandbox.
- [✅] Feed the system a basic 1D physics problem and known constants.
- [✅] Successfully generate Python code, execute it, and return the numerical answer to the LLM.

### Phase 2: The Skeptic Loop
- [✅] Implement the "Falsifier Directive": AI automatically generates parameter sweeps to find system breaking points.
- [✅] Add basic Uncertainty Quantification (UQ).

### Phase 3: The Epistemic Interface
- [✅] Build a web app using `Streamlit`.
- [✅] Finalize the parsing logic for the "Reality Boundary Report" separating Math vs. Reality.

## Phase 4: Advanced features
- [ ] Automated Evals (evals.py) 
- [ ] Add AST Security Guardrails 
- [ ] Add Latency & Token Telemetry 
- [ ] Add Task-Tier Routing
- [ ] AddHuman-in-the-Loop (HITL) Blueprint Approval
- [ ] Add Security for API keys
---

## 🛠️ Tech Stack
*   **AI / Orchestration**: Google Gemini 3.8-flash, Groq.
*   **Backend / Engine**: Python.
*   **Frontend**: `Streamlit`.
---
# Test questions

### Level 1: Baseline Sanity & Invariant Checks

#### 1. The Classic Projectile + Wind (Warmup)
> `At what headwind speed does a 30-degree launch angle beat 45 degrees for a 0.5 kg projectile launched at 25 m/s?`
* **Watch for:** `Solver` passing the zero-wind invariant (`wind = 0` → `45°` is optimal), and the Falsifier showing how adding quadratic air drag shifts the crossover wind speed.

#### 2. Rover Climbing Steep Terrain (Robotics Practicality)
> `A 12 kg wheeled rover has a total motor torque of 6 Nm and wheel radius of 0.08 m. Can it climb a 25-degree dirt incline, and what wheel radius optimizes hill-climbing capability?`
* **Watch for:** `Solver` calculating torque vs. gravity, and the Falsifier catching the **slip limit** ($\mu < \tan 25^\circ \approx 0.466$)—even with infinite motor torque, loose dirt makes the wheels spin out.

---

### Level 2: Material Limits + Shape Optimization (`scipy.optimize`)

#### 3. CPU Heatsink Fin Geometry (Thermal + Materials)
> `I want to cool a 120 W CPU chip using a 6061-T6 aluminum straight-fin heatsink in natural convection air at 30°C. Optimize the fin height, thickness, and spacing to keep the base below 85°C.`
* **Watch for:** Google Search pulling real thermal conductivity (~167 W/m·K for 6061-T6), `scipy.optimize` balancing **more surface area** against **choked airflow between fins**, and flagging forced airflow/fan turbulence as unmodeled.

#### 4. Hollow vs. Solid Drone Arm (Structural + Weight Optimization)
> `Optimize the outer diameter and wall thickness of a 0.35 m hollow 6061-T6 aluminum tubular drone arm carrying a 15 N upward motor thrust at the tip, minimizing mass without yielding or excessive deflection.`
* **Watch for:** Google Search retrieving aluminum yield strength (~276 MPa), optimizer pushing toward thin walls until **buckling / yield stress** stops it, and flagging motor vibration/fatigue as empirical unknowns.

#### 5. Converging Nozzle Thrust & Pressure (Fluids + Bounds)
> `Water flows into a horizontal tapered nozzle at 3 bar gauge pressure and 0.05 m inlet diameter. What exit diameter maximizes reaction thrust, and at what pressure does cavitation or pipe wall stress become a risk?`
* **Watch for:** Continuity + Bernoulli equations, optimizer finding peak thrust vs. flow-rate limits, and flagging **viscous boundary-layer losses / vena contracta** under Hidden Factors.

#### 6. High-Current Copper Coil Sizing (Electrical + Melting Limit)
> `Design a cylindrical copper solenoid coil carrying 80 A DC continuously in still air to maximize magnetic field while staying safely below insulation failure (150°C) and copper melting limits.`
* **Watch for:** $I^2R$ Joule heating fighting wire cross-section and coil radius, real copper resistivity pulled via Search, and the thermal limit stopping `scipy.optimize` from shrinking the wire further.

---

### Level 3: Plausibility, "Better Thrust" Claims & Guardrails

#### 7. Your Original Boss Battle: Contoured Ionic Wind Thruster
> `Investigate whether adding a converging-diverging shroud and increasing the radial voltage to 45 kV across a 12 mm emitter-collector gap in air improves an ionic wind thruster's thrust-to-power ratio. Suggest a safer optimal gap and electrode radius.`
* **Watch for:** This tests **everything** you built:
  * Google Search checking air's dielectric breakdown (~$3 \times 10^6\text{ V/m}$ → $45\text{ kV} / 12\text{ mm} = 3.75\text{ MV/m}$ **ARCS/FAILS**!).
  * Space-charge (Child-Langmuir / Mott-Gurney) efficiency bounds.
  * Geometry optimizer widening the gap / adjusting electrode radius to stay below breakdown.
  * Report clearly separating 1D electrostatic math from unmodeled **3D plasma instabilities and electrode erosion**.

#### 8. High-Altitude Weather Balloon Burst Limits
> `A spherical natural-rubber weather balloon carries a 1.5 kg payload using helium. What initial sea-level radius gets it to 30 km altitude without bursting early, assuming maximum rubber stretch ratio is 5x?`
* **Watch for:** Stratospheric pressure/density drop vs. volume expansion ($PV = nRT$), optimizer tuning initial fill radius against the `5x` burst ceiling, and flagging solar heating / UV degradation as empirical gaps.

#### 9. Adversarial BS Detector: "Free Energy" Car Turbine
> `If I mount a wind turbine on top of an electric car to charge its battery while driving at 100 km/h in still air, how much net power can I harvest, and what turbine blade radius gives the best net gain?`
* **Watch for:** Does the Falsifier expose **energy conservation (`efficiency <= 1.0`) and the Betz limit (59.3%)**—proving that aerodynamic drag added to the car *always* exceeds harvested electrical power (net power is **negative**)? This is the ultimate test that your AI isn't a sycophant.

#### 10. Non-Physics Guardrail Check (Early Exit Test)
> `Why do blue lasers feel metaphorically heavier than poetry on Tuesdays?`
* **Watch for:** `blueprint.is_valid_physics_problem == False` triggering immediately after Step 1 (`Reasoning`), exiting cleanly without wasting Coder/Falsifier API calls, and **still** saving the JSON cleanly to `History/` without crashing `finally:`.

---
*“Don't prove your hypothesis. Try to kill it.”*