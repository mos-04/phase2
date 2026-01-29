@echo off
cd /d "%~dp0"
echo Installing Python deps if needed...
pip install -r requirements.txt -q
set PYTHONPATH=%CD%
echo Starting API on http://localhost:8000
python main.py
