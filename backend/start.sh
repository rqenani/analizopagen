#!/usr/bin/env bash
set -e
python3 -m venv .venv || true
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
export API_KEY=changeme
export ALLOWED_ORIGINS="*"
uvicorn main:app --host 0.0.0.0 --port 8000