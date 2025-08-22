@echo off
cd /d %~dp0
python -V >nul 2>&1 || (echo Please install Python 3.11+ & pause & exit /b)
if not exist .venv (
  python -m venv .venv
)
call .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
set API_KEY=changeme
set ALLOWED_ORIGINS=*
uvicorn main:app --host 0.0.0.0 --port 8000