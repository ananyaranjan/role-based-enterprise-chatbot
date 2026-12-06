@echo off
echo Creating virtual environment...
python -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts\make_sample_data.py
echo.
echo Opening VS Code...
code .
echo Done. In VS Code press Ctrl+Shift+B to run the app.
pause
