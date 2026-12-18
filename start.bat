@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3 is required. Install it from python.org first.
  pause
  exit /b 1
)
echo Installing backend packages...
python -m pip install -r backend\requirements.txt
if errorlevel 1 ( echo pip install failed & pause & exit /b 1 )
echo Building frontend...
cd frontend
call npm install
if errorlevel 1 ( echo npm install failed & pause & exit /b 1 )
call npm run build
if errorlevel 1 ( echo build failed & pause & exit /b 1 )
cd ..
echo.
echo Couch is running at http://localhost:8000
start "" http://localhost:8000
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
pause
