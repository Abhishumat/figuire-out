# LOGIQ

LOGIQ is a Streamlit problem-solving app for maths, physics, and chemistry. Home sends a question to Chat; before solving it, LOGIQ proposes a short blueprint for the student to approve. Graph Lab supports preset curves and safely checked math expressions.

## Run locally on Windows

From this folder, install dependencies and start Streamlit:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If the `python` command is unavailable, use the interpreter selected by VS Code's **Python: Select Interpreter** command, for example:

```powershell
$py = "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\python.exe"
& $py -m pip install -r requirements.txt
& $py -m streamlit run app.py
```

## Gemini API key

For local work, you can enter a key in **Settings**; it is held in Streamlit session memory and cleared when removed or when the session ends. Or set an environment variable before starting the app:

```powershell
$env:GEMINI_API_KEY = "your-key"
python -m streamlit run app.py
```

For deployment, add `GEMINI_API_KEY` through the host's secret manager or Streamlit secrets. A local `.streamlit/secrets.toml` is ignored by Git. Never paste a real key into source code, commit it, or put it in an eval report. The Settings input is masked; API keys and question text are not added to telemetry, and raw SDK error messages are hidden.

When a user enters their own key into a hosted app, the app server must receive it to make the Gemini request. Use a trusted deployment and HTTPS; the app keeps the value only in that user's active session and does not save it to a database.

## Evals

Run offline checks for task routing, response schemas, and safe graph expressions:

```powershell
python evals.py
```

Run the same checks plus three live Gemini answer checks:

```powershell
$env:GEMINI_API_KEY = "your-key"
python evals.py --live
```

Live evals make API calls and use quota. They print pass/fail, duration, and token counts; they do not save prompts or API keys.

## Agent controls

- **Task-tier routing:** a small local heuristic routes short prompts to a fast model, regular prompts to the standard model, and prompts with multi-step reasoning cues to a more capable model. It does not classify the school subject. Model IDs can be overridden with `LOGIQ_MODEL_QUICK`, `LOGIQ_MODEL_STANDARD`, `LOGIQ_MODEL_COMPLEX`, and `LOGIQ_MODEL_BLUEPRINT`.
- **Human approval:** the blueprint is shown in Chat before LOGIQ generates the worked solution. Approve it to continue or reject it to stop the solve.
- **Telemetry:** each Gemini call records task tier, model, latency, and token counts when the API provides them. The last 100 calls remain in the current Streamlit session only.
- **AST graph guardrails:** Graph Lab accepts arithmetic expressions over `x` and a small math-function set. It parses and walks an allow-listed Python AST, then evaluates approved nodes directly. It never calls `eval`, `exec`, or `compile`; syntax, depth, power, input-range, sample-count, and output-size limits are checked.
- **Session state:** chats, home draft, graph settings, and telemetry are kept in memory for the active app session and are not persisted to a database. Gemini Interactions use `store=False`.

## Files

- `app.py` — Streamlit UI, navigation, session state, settings, and approval flow.
- `agent.py` — tier routing, Gemini calls, telemetry extraction, and response validation.
- `graphing.py` — preset curves and AST-guarded expression sampling.
- `evals.py` — offline checks plus optional live answer evaluations.
- `assets/` — LOGIQ favicon assets.
