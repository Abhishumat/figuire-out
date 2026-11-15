# LOGIQ

LOGIQ is a Streamlit learning studio for maths, physics, and chemistry. Home collects a problem; Chat gives its worked solution and keeps follow-up questions in a separate conversation. The top navigation also has Graph Lab and Settings.

## Run locally (Windows PowerShell)

1. Open a terminal in this project folder:

   ```powershell
   cd "$HOME\Documents\Codex\2026-11-06\i-want-you-to-build-a\outputs\logiq"
   ```

2. Install the dependencies into the same Python environment that will run the app:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Launch the app:

   ```powershell
   python -m streamlit run app.py
   ```

If PowerShell says `python` was not found, refresh the **Python (default)** `python.exe` and `python3.exe` aliases in Windows **Manage app execution aliases**, then restart the terminal. If that does not work, use the interpreter path shown by VS Code's **Python: Select Interpreter** command. For the Python 3.14 installation from the setup screenshots, this path may work:

```powershell
$py = "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\python.exe"
& $py -m pip install -r requirements.txt
& $py -m streamlit run app.py
```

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
