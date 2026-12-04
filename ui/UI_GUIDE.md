# UI guide and meeting notes

## First: this repository has two Streamlit entry points

The `ui/` directory now contains the standalone LOGIQ study app and the original Figuire-Out interface. They share a folder, but they are separate apps.

| App | Start command | What it opens |
| --- | --- | --- |
| Figuire-Out | From the repository root: `python -m streamlit run app.py` | The physics/engineering investigation app in `ui/pages.py` |
| LOGIQ | In PowerShell: `Set-Location ui`, then `python -m streamlit run logiq_app.py` | The maths, physics, and chemistry learning app in `ui/logiq_app.py` |

LOGIQ has its own `logiq_` code files and its own favicon and theme. The original interface uses `pages.py`, `state.py`, `renderer.py`, and `styles.css`. Starting one app does not start the other.

## LOGIQ in one minute

LOGIQ has four pages: **Home**, **Chat**, **Graph Lab**, and **Settings**. A question entered on Home creates a conversation and opens Chat. LOGIQ first proposes a plan; the student can review it before asking LOGIQ to produce the worked answer. The sidebar keeps the current session's chat list available while moving between pages.

### The question flow

```mermaid
flowchart LR
    A[Enter a question on Home] --> B[Create a chat and open Chat]
    B --> C[LOGIQ drafts a plan]
    C --> D{Student approves?}
    D -- Yes --> E[LOGIQ solves from the approved plan]
    E --> F[Show steps, answer, concepts, and quick check]
    D -- No --> G[Stop this solve]
    F --> H[Ask a follow-up in the same chat]
```

In code, Home creates a pending message and switches to Chat. Chat sends that message to the Gemini-backed agent to draft a blueprint. The proposed steps and assumptions appear with **Approve plan & solve** and **Reject plan** buttons. Approval starts a second request for the worked solution; rejection ends that solve. A follow-up stays in the same conversation.

The two requests have their own loading status and animated dots. Streamlit runs each request synchronously, so the status is shown while the model call is in progress and the page continues when the response returns.

## What each page does

| Page | What the student sees or does |
| --- | --- |
| **Home** | A short introduction and one question box. Pressing Enter creates a chat and opens Chat with that question. |
| **Chat** | The question, proposed plan, approval controls, then a worked answer. The answer includes the core idea, numbered reasoning steps, final answer, key concepts, related concepts, and a quick check when the model returns them. A text box at the bottom sends follow-ups. |
| **Graph Lab** | Choose a preset curve or enter an expression in `x`, set the x-axis range, then select **Approve & plot**. The app keeps the last approved graph visible while edits are made. |
| **Settings** | Add or remove a masked Gemini API key for this session. View the number of model calls, known token count, and average latency for this session. |

The top navigation switches pages. The left sidebar shows whether Gemini is configured, offers **New chat**, and lists chats from the current session. Selecting a chat returns to it.

## Graph Lab: what is connected today

Graph Lab currently works on its own; chat answers do not create graphs automatically. It has a few ready-made curves plus a custom expression option. Custom expressions accept `x`, basic arithmetic, bounded powers, and one-argument functions such as `sin`, `sqrt`, and `exp`.

Before sampling, `logiq_graphing.py` parses the expression and accepts only an allow-listed Python syntax tree. It evaluates the approved math operations directly; it does not run arbitrary Python with `eval` or `exec`. Expression length, nesting, exponent size, x-range, sample count, and output size are limited. This is the current safe demo method that could later be connected to an AI-generated graph description.

## State, keys, and telemetry

Streamlit reruns the app when a page or widget changes. LOGIQ stores the Home draft, conversations, active chat, chat drafts, graph settings, session key, and telemetry in `st.session_state`, so they remain available across page navigation and reruns in the active session. They are not stored in a database; they can disappear when the session ends or restarts.

The app looks for a key in this order: the key entered in Settings, `GEMINI_API_KEY` or `GOOGLE_API_KEY` in the environment, then `GEMINI_API_KEY` in Streamlit secrets. A key entered in Settings is masked and held in session memory. The app sends it to Gemini when making a model request; it does not put it in chat, telemetry, or project files.

Telemetry is limited to request stage, task tier, model, latency, and token counts when available. The app keeps at most 100 records in the current session. It does not include the question text or API key.

## Where to look in the code

| File | Responsibility |
| --- | --- |
| `logiq_app.py` | Page layout and navigation, sidebar chat list, session state, blueprint approval, loading status, and rendering the solution. |
| `logiq_agent.py` | Task-tier routing, Gemini blueprint and solution requests, response checks, and request metrics. |
| `logiq_graphing.py` | Preset curves and the restricted expression parser/sampler. |
| `logiq_evals.py` | Offline checks and optional live Gemini evaluations; this is not the app entry point. |
| `.streamlit/config.toml` | LOGIQ theme settings. They load when the app is started from the `ui/` directory. |
| `assets/` | LOGIQ favicon files. |

## Short meeting talk track

> LOGIQ is a four-page Streamlit study app. A question from Home opens a chat. The AI first shows a plan, so the student can approve or reject it, then it gives a step-by-step answer with concepts to explore. Graph Lab can plot preset curves or safely checked math expressions, but it is not connected to chat yet. The pages keep their drafts and settings in the current Streamlit session. This repo also has a separate Figuire-Out app launched from the root `app.py`.

## Handy answers

- **Which command starts LOGIQ?** Change to `ui/` and run `python -m streamlit run logiq_app.py`.
- **Which command starts Figuire-Out?** From the repository root, run `python -m streamlit run app.py`.
- **Why does a question open a different screen?** Home creates the conversation, then Streamlit switches to Chat to show progress and the answer.
- **Can the student review the AI's plan?** Yes. The answer request starts only after the plan is approved.
- **Does Graph Lab execute AI-written Python?** No. It accepts a small math grammar and samples it through the AST allow-list.
- **Are chats saved permanently?** No. LOGIQ's chats and page settings are session state, not database records.
