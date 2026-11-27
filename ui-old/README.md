# LOGIQ

LOGIQ is a Streamlit learning studio for maths, physics, and chemistry. Home collects a problem; Chat gives its worked solution and keeps follow-up questions in a separate conversation. The top navigation also has Graph Lab and Settings.

## Gemini key

Open **Settings** in LOGIQ and save a key for the current app session. The password field is masked; the key is kept in session memory only, can be removed there, and is never written to the code or a project file. Alternatively, set `GEMINI_API_KEY` in the environment or Streamlit secrets. Create a key in [Google AI Studio](https://aistudio.google.com/app/apikey).

## Pages and state

- **Home** submits its question with Enter and restores the last submitted question when you return.
- **Chat** keeps conversations and follow-ups in the left history panel for the current app session.
- **Graph Lab** keeps its selected demo curve and x-axis range for the current session.
- Session state resets when the app session ends; chats are not saved to a database. Gemini interactions use `store=False`.

The dummy graph is prepared in `graphing.py`: it samples an allow-listed function into x/y points and renders them with Streamlit's line chart. Future AI graph output should provide a validated function kind and numeric range, never executable Python.

## Deploy

Deploy this folder as a Streamlit app and add `GEMINI_API_KEY` to deployment secrets. `.streamlit/config.toml` sets the dark LOGIQ palette; `assets/favicon.png` is the browser favicon and `assets/favicon.svg` is the source mark.
