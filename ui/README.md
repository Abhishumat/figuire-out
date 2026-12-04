# LOGIQ

LOGIQ is a Streamlit problem-solving app for maths, physics, and chemistry. It works through a question, offers a blueprint for approval, explains key ideas, and includes a graphing lab with safely checked math expressions.

For a screen-by-screen walkthrough, flow diagram, and meeting talk track, see [UI_GUIDE.md](UI_GUIDE.md).
For a presenter-ready plain-text explanation, see [LOGIQ_UI_EXPLANATION.txt](LOGIQ_UI_EXPLANATION.txt).

## Run locally on Windows

From the repository root, open PowerShell and run:

```powershell
Set-Location ui
python -m pip install -r requirements.txt
python -m streamlit run logiq_app.py
```

Starting the app from `ui/` also loads its `.streamlit/config.toml` theme.

## Gemini API key

For local use, enter your key in **Settings**. It stays in Streamlit session memory. Or set an environment variable before starting the app:

```powershell
$env:GEMINI_API_KEY = "your-key"
python -m streamlit run logiq_app.py
```

For deployment, add `GEMINI_API_KEY` through the host's secret manager or Streamlit secrets. A local `.streamlit/secrets.toml` is ignored by Git. Never paste a real key into source code or commit it.

## Evals

Run offline checks for task routing, response schemas, and safe graph expressions:

```powershell
python logiq_evals.py
```

Run the same checks plus three live Gemini answer checks:

```powershell
$env:GEMINI_API_KEY = "your-key"
python logiq_evals.py --live
```

Live evals make API calls and use quota. They print pass/fail, duration, and token counts; they do not save prompts or API keys.

## Files

- `logiq_app.py` — Streamlit UI, navigation, session state, settings, and approval flow.
- `logiq_agent.py` — tier routing, Gemini calls, telemetry extraction, and response validation.
- `logiq_graphing.py` — preset curves and AST-guarded expression sampling.
- `logiq_evals.py` — offline checks plus optional live answer evaluations.
- `assets/` — LOGIQ favicon assets.
