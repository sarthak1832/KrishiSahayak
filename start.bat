@echo off
title KrishiSahayak - Starting Services
setlocal enabledelayedexpansion

set PROJECT_DIR=%~dp0
set LOG_DIR=%PROJECT_DIR%logs

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

echo ====================================
echo   KrishiSahayak - Starting Services
echo ====================================
echo.

:: ── Check GEMINI_API_KEY ─────────────────────────────────────
if "%GEMINI_API_KEY%"=="" (
    if exist "%PROJECT_DIR%.env" (
        for /f "usebackq tokens=1,2 delims==" %%a in ("%PROJECT_DIR%.env") do (
            if "%%a"=="GEMINI_API_KEY" set GEMINI_API_KEY=%%b
        )
    )
)

if "%GEMINI_API_KEY%"=="" (
    echo ERROR: GEMINI_API_KEY is not set!
    echo   1. Get a free key: https://aistudio.google.com/app/apikey
    echo   2. Then run:
    echo      set GEMINI_API_KEY=your-key-here
    echo      start.bat
    echo.
    echo   Or add it to your .env file:
    echo      echo GEMINI_API_KEY=your-key-here ^> .env
    pause
    exit /b 1
)

:: ── Check PostgreSQL ─────────────────────────────────────────
echo Checking PostgreSQL...
psql -U krishiuser -d krishisahayak -c "SELECT 1" >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERROR: PostgreSQL is not running or database not set up.
    echo   Run setup-db.bat first to create the database.
    pause
    exit /b 1
)
echo   PostgreSQL is ready!

:: ── Start ML Service ─────────────────────────────────────────
echo.
echo Starting ML Service (port 8000)...
cd /d "%PROJECT_DIR%ml-service"

if not exist "venv" (
    echo   ERROR: Python venv not found. Create it first:
    echo   cd ml-service ^&^& python -m venv venv ^&^& venv\Scripts\activate ^&^& pip install -r requirements.txt
    pause
    exit /b 1
)

start /B "ML-Service" cmd /c "venv\Scripts\activate && set GEMINI_API_KEY=%GEMINI_API_KEY% && uvicorn app.main:app --port 8000 > "%LOG_DIR%\ml.log" 2>&1"

echo   Waiting for ML Service...
set /a count=0
:wait_ml
timeout /t 2 /nobreak >nul
curl -s http://localhost:8000/health >nul 2>&1
if not errorlevel 1 goto ml_ready
set /a count+=1
if %count% geq 20 (
    echo   ERROR: ML Service failed to start. Check logs\ml.log
    pause
    exit /b 1
)
goto wait_ml
:ml_ready
echo   ML Service ready!

:: ── Start Spring Boot Backend ────────────────────────────────
echo.
echo Starting Backend (port 8080)...
cd /d "%PROJECT_DIR%backend"
start /B "Backend" cmd /c "mvn spring-boot:run > "%LOG_DIR%\backend.log" 2>&1"

echo   Waiting for Backend (takes ~30 seconds)...
set /a count=0
:wait_backend
timeout /t 3 /nobreak >nul
curl -s http://localhost:8080/api/health >nul 2>&1
if not errorlevel 1 goto backend_ready
set /a count+=1
if %count% geq 40 (
    echo   ERROR: Backend failed to start. Check logs\backend.log
    pause
    exit /b 1
)
goto wait_backend
:backend_ready
echo   Backend ready!

:: ── Start React Frontend ─────────────────────────────────────
echo.
echo Starting Frontend (port 5173)...
cd /d "%PROJECT_DIR%frontend"

if not exist "node_modules" (
    echo   Installing npm dependencies...
    call npm install > "%LOG_DIR%\npm-install.log" 2>&1
)

start /B "Frontend" cmd /c "npm run dev > "%LOG_DIR%\frontend.log" 2>&1"
timeout /t 5 /nobreak >nul

echo   Frontend ready!

:: ── Done ─────────────────────────────────────────────────────
echo.
echo ====================================
echo   All services started!
echo ====================================
echo.
echo   App:      http://localhost:5173
echo   Backend:  http://localhost:8080
echo   ML Docs:  http://localhost:8000/docs
echo.
echo   Logs: %LOG_DIR%
echo   Stop: stop.bat
echo.
echo Press any key to keep this window open...
pause >nul
