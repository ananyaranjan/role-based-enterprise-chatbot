#!/usr/bin/env bash
set -e
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python scripts/make_sample_data.py
code . || echo "Open this folder in VS Code manually."
echo "Done. In VS Code press Ctrl+Shift+B (Cmd+Shift+B on Mac) to run the app."
