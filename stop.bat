@echo off
echo ====================================
echo   KrishiSahayak - Stopping Services
echo ====================================

:: Kill processes on our ports
for %%p in (8000 8080 5173) do (
    for /f "tokens=5" %%a in ('netstat -aon ^| findstr :%%p ^| findstr LISTENING') do (
        taskkill /PID %%a /F >nul 2>&1
        echo   Stopped process on port %%p (PID: %%a)
    )
)

:: Also kill by name if needed
taskkill /IM "uvicorn.exe" /F >nul 2>&1
taskkill /IM "java.exe" /F >nul 2>&1

echo.
echo All services stopped!
pause
