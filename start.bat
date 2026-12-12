@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo First run setup.bat to install dependencies.
  pause
  exit /b 1
)
start "ResumeIQ Backend" cmd /k ".venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000"
start "ResumeIQ Dashboard" cmd /k ".venv\Scripts\python.exe -m streamlit run dashboard.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --server.maxUploadSize 5 --browser.gatherUsageStats false"
echo Open http://127.0.0.1:8501 after the servers start.
pause
