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
| OS                   | Windows 10/11 / Ubuntu 24.0.1 (x64)        |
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
pip install google-genai openai numpy sympy scipy streamlit dotenv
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

The cleanest and safest way to handle your key is by saving it as an environment variable.

* Mac/Linux (Terminal): ```export GEMINI_API_KEY="your_api_key_here"```
* Windows (CMD): ```set GEMINI_API_KEY="your_api_key_here"```
* Windows (PowerShell): ```[System.Environment]::SetEnvironmentVariable('GEMINI_API_KEY', 'YOUR_API_KEY', 'User')```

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
streamlit run Ui\Webui_test.py 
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

## 🗺️ Roadmap & Milestones (3-Month Plan)

### Phase 1: The Linear Pipeline (Current)
- [✅] Connect LLM API to a secure Python execution sandbox.
- [✅] Feed the system a basic 1D physics problem and known constants.
- [✅] Successfully generate Python code, execute it, and return the numerical answer to the LLM.

### Phase 2: The Skeptic Loop
- [ ] Implement the "Falsifier Directive": AI automatically generates parameter sweeps to find system breaking points.
- [ ] Add basic Uncertainty Quantification (UQ).

### Phase 3: The Epistemic Interface
- [ ] Build a sleek web app using `Streamlit`.
- [ ] Finalize the parsing logic for the "Reality Boundary Report" separating Math vs. Reality.

---

## 🛠️ Tech Stack
*   **AI / Orchestration**: Google Gemini 3.8-flash, Groq, LangChain/LlamaIndex (optional for routing).
*   **Backend / Engine**: Python 3.10+, `numpy`, `scipy`, `sympy`.
*   **Frontend**: `Streamlit`.

---

## 👥 Team Roles

To maximize efficiency, our team of three operates under strict modularity:
1.  **Systems Architect**: Handles LLM prompting loops, epistemic logic, and final report generation.
2.  **Tools Engineer**: Builds the Python sandbox (safely executing `exec`/`subprocess` code generated by the LLM) and manages API integrations.
3.  **Data & QA Engineer**: Curates the foundational physics test cases, mathematically verifies the AI's Python outputs manually, and constructs the JSON hypothesis files used for testing.

---
*“Don't prove your hypothesis. Try to kill it.”*

find out  hidden variables/factors
if given a better model, which is suspposed to give better thrust,

find ot how efifcient, plausible it is, theoritically, how practically possible
materials as well
shape and geometry
better if it suggets a better shape

adv stage, actually simulate model.