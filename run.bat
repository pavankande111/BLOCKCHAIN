@echo off
echo Starting CAF-IETS Quantum-Resistant e-Voting Prototype...
echo Server will be available at http://127.0.0.1:8000
".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
