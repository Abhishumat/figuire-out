# app.py
from pathlib import Path
from ui.pages import FigureOutApp


FigureOutApp(Path('styles.css').resolve().parent).run()