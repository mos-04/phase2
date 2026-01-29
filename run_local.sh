#!/bin/bash
# Run AS2-CAMTC locally: start API and dashboard (in background). Open 2 terminals for best experience.

cd "$(dirname "$0")"
echo "=== 1. Installing Python deps ==="
pip install -r requirements.txt -q
export PYTHONPATH="$(pwd)"
echo "=== 2. Starting API on http://localhost:8000 ==="
python main.py
