@echo off
echo Starting Job Tracker...

start "Backend" cmd /k "cd /d %~dp0 && python -m uvicorn main:app --reload --port 8000"
timeout /t 2 /nobreak > nul
start "Frontend" cmd /k "cd /d %~dp0\web && npm run dev"

echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:5173
echo API Docs: http://localhost:8000/docs
echo.
pause