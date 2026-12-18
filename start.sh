#!/bin/sh
cd "$(dirname "$0")"
pip install -r backend/requirements.txt
cd frontend && npm install && npm run build && cd ..
echo "Couch is running at http://localhost:8000"
exec uvicorn backend.main:app --host 0.0.0.0 --port 8000
