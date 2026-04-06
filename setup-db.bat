@echo off
echo ====================================
echo   KrishiSahayak - PostgreSQL Setup
echo ====================================
echo.

:: Check if psql is available
where psql >nul 2>&1
if errorlevel 1 (
    echo ERROR: psql not found!
    echo   Install PostgreSQL from: https://www.postgresql.org/download/windows/
    echo   Make sure to add PostgreSQL bin folder to PATH during installation.
    echo   Default path: C:\Program Files\PostgreSQL\15\bin
    pause
    exit /b 1
)

echo Checking PostgreSQL connection...

:: Try connecting with postgres user (default on Windows EDB installer)
psql -U postgres -d postgres -c "SELECT 1" >nul 2>&1
if errorlevel 1 (
    echo ERROR: Cannot connect to PostgreSQL.
    echo   Make sure PostgreSQL service is running:
    echo   1. Open Services (Win+R, type services.msc)
    echo   2. Find "postgresql-x64-15" and Start it
    echo   Or run: net start postgresql-x64-15
    pause
    exit /b 1
)
echo   PostgreSQL is running!

echo.
echo Creating database user 'krishiuser'...
psql -U postgres -d postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='krishiuser'" | findstr "1" >nul 2>&1
if not errorlevel 1 (
    echo   User 'krishiuser' already exists.
) else (
    psql -U postgres -d postgres -c "CREATE USER krishiuser WITH PASSWORD 'krishi123';"
    echo   User created.
)

echo.
echo Creating database 'krishisahayak'...
psql -U postgres -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='krishisahayak'" | findstr "1" >nul 2>&1
if not errorlevel 1 (
    echo   Database 'krishisahayak' already exists.
) else (
    psql -U postgres -d postgres -c "CREATE DATABASE krishisahayak OWNER krishiuser;"
    echo   Database created.
)

psql -U postgres -d postgres -c "GRANT ALL PRIVILEGES ON DATABASE krishisahayak TO krishiuser;" >nul 2>&1

echo.
echo ====================================
echo   Database setup complete!
echo ====================================
echo.
echo   Next steps:
echo   1. Set your Gemini API key:
echo      set GEMINI_API_KEY=your-key-here
echo   2. Run: start.bat
echo.
pause
