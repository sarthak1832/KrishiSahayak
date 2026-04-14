#!/bin/bash

PROJECT_DIR="$HOME/Desktop/krishisahayak"
PID_FILE="$PROJECT_DIR/.pids"
LOG_DIR="$PROJECT_DIR/logs"

mkdir -p "$LOG_DIR"

echo "🌾 Starting KrishiSahayak..."
echo ""

# ── Check GEMINI_API_KEY ─────────────────────────────────────────
if [ -z "$GEMINI_API_KEY" ]; then
  # Try loading from .env file
  if [ -f "$PROJECT_DIR/.env" ]; then
    export $(grep -v '^#' "$PROJECT_DIR/.env" | grep GEMINI_API_KEY | xargs)
  fi
fi

if [ -z "$GEMINI_API_KEY" ]; then
  echo "❌ GEMINI_API_KEY is not set!"
  echo "   1. Get a free key: https://aistudio.google.com/app/apikey"
  echo "   2. Then run:"
  echo "      export GEMINI_API_KEY=\"your-key-here\""
  echo "      ./start.sh"
  echo ""
  echo "   Or add it to your .env file:"
  echo "      echo 'GEMINI_API_KEY=your-key-here' >> .env"
  exit 1
fi

# ── Kill any stale processes on our ports ────────────────────────
for PORT in 8000 8080 5173; do
  PIDS=$(lsof -ti :$PORT 2>/dev/null)
  if [ -n "$PIDS" ]; then
    echo "   Stopping old process on port $PORT..."
    echo "$PIDS" | xargs kill -9 2>/dev/null
    sleep 1
  fi
done

# ── Detect psql and check PostgreSQL ─────────────────────────────
echo "🐘 Checking PostgreSQL..."

if command -v psql &>/dev/null; then
  PSQL="psql"
elif [ -x "/Library/PostgreSQL/15/bin/psql" ]; then
  PSQL="/Library/PostgreSQL/15/bin/psql"
elif [ -x "/opt/homebrew/bin/psql" ]; then
  PSQL="/opt/homebrew/bin/psql"
elif [ -x "/usr/local/bin/psql" ]; then
  PSQL="/usr/local/bin/psql"
else
  echo "   ❌ psql not found! Install PostgreSQL first:"
  echo "   brew install postgresql@15 && brew services start postgresql@15"
  exit 1
fi

# Try connecting with current user first (Homebrew), then 'postgres' (EDB)
if $PSQL -U krishiuser -d krishisahayak -c "SELECT 1" >/dev/null 2>&1; then
  echo "   ✅ PostgreSQL is running and database is ready!"
else
  echo ""
  echo "   ❌ PostgreSQL is not running or database not set up."
  echo ""
  echo "   Run this ONE TIME in your Terminal to fix it:"
  echo "   ──────────────────────────────────────────────"
  echo "   bash $PROJECT_DIR/setup-db.sh"
  echo "   ──────────────────────────────────────────────"
  echo ""
  echo "   Then run ./start.sh again."
  exit 1
fi

# ── Start ML Service (FastAPI + Gemini) ──────────────────────────
echo ""
echo "🤖 Starting ML Service (port 8000)..."
cd "$PROJECT_DIR/ml-service"

if [ ! -d "venv" ]; then
  echo "   ❌ Python venv not found. Create it first:"
  echo "   cd ml-service && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

source venv/bin/activate
GEMINI_API_KEY="$GEMINI_API_KEY" uvicorn app.main:app --host 0.0.0.0 --port 8000 > "$LOG_DIR/ml.log" 2>&1 &
ML_PID=$!
echo "   PID: $ML_PID"

echo "   Waiting for ML Service..."
ATTEMPT=0
MAX_ATTEMPTS=30
while [ $ATTEMPT -lt $MAX_ATTEMPTS ]; do
  ATTEMPT=$((ATTEMPT + 1))

  # Check if process is still alive
  if ! kill -0 $ML_PID 2>/dev/null; then
    echo "   ❌ ML Service process died. Check logs/ml.log"
    tail -20 "$LOG_DIR/ml.log"
    exit 1
  fi

  if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "   ✅ ML Service ready!"
    break
  fi

  if [ $ATTEMPT -eq $MAX_ATTEMPTS ]; then
    echo "   ❌ ML Service failed to start after 60s. Check logs/ml.log"
    tail -20 "$LOG_DIR/ml.log"
    exit 1
  fi
  sleep 2
done

# ── Start Spring Boot Backend ────────────────────────────────────
echo ""
echo "🍃 Starting Backend (port 8080)..."
cd "$PROJECT_DIR/backend"
mvn spring-boot:run > "$LOG_DIR/backend.log" 2>&1 &
BACKEND_PID=$!
echo "   PID: $BACKEND_PID"

echo "   Waiting for Backend (takes ~30 seconds)..."
ATTEMPT=0
MAX_ATTEMPTS=40
while [ $ATTEMPT -lt $MAX_ATTEMPTS ]; do
  ATTEMPT=$((ATTEMPT + 1))

  if ! kill -0 $BACKEND_PID 2>/dev/null; then
    echo "   ❌ Backend process died. Check logs/backend.log"
    tail -20 "$LOG_DIR/backend.log"
    exit 1
  fi

  if curl -s http://localhost:8080/api/health > /dev/null 2>&1; then
    echo "   ✅ Backend ready!"
    break
  fi

  if [ $ATTEMPT -eq $MAX_ATTEMPTS ]; then
    echo "   ❌ Backend failed to start. Check logs/backend.log"
    tail -20 "$LOG_DIR/backend.log"
    exit 1
  fi
  sleep 3
done

# ── Start React Frontend ─────────────────────────────────────────
echo ""
echo "⚛️  Starting Frontend (port 5173)..."
cd "$PROJECT_DIR/frontend"

if [ ! -d "node_modules" ]; then
  echo "   Installing npm dependencies..."
  npm install > "$LOG_DIR/npm-install.log" 2>&1
fi

npm run dev > "$LOG_DIR/frontend.log" 2>&1 &
FRONTEND_PID=$!
echo "   PID: $FRONTEND_PID"

sleep 5
if ! lsof -i :5173 >/dev/null 2>&1; then
  echo "   ❌ Frontend failed to start. Check logs/frontend.log"
  exit 1
fi
echo "   ✅ Frontend ready!"

# ── Save PIDs ────────────────────────────────────────────────────
echo "$ML_PID"       > "$PID_FILE"
echo "$BACKEND_PID" >> "$PID_FILE"
echo "$FRONTEND_PID" >> "$PID_FILE"

# ── Done ─────────────────────────────────────────────────────────
echo ""
echo "✅ All services started!"
echo ""
echo "   🌐 App:      http://localhost:5173"
echo "   🔧 Backend:  http://localhost:8080"
echo "   🤖 ML Docs:  http://localhost:8000/docs"
echo ""
echo "   📋 Logs: $LOG_DIR/"
echo "   🛑 Stop: ./stop.sh"
