@echo off
setlocal

cd /d "%~dp0"

if not exist ".venv" (
  python -m venv .venv
)

call ".venv\\Scripts\\activate.bat"

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

set APP_PORT=8501

uvicorn app.main:app --reload --host 0.0.0.0 --port %APP_PORT%

