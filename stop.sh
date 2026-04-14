#!/bin/bash

PROJECT_DIR="$HOME/Desktop/krishisahayak"
PID_FILE="$PROJECT_DIR/.pids"

echo "🛑 Stopping KrishiSahayak..."

# ── Kill by saved PIDs ───────────────────────────────────────────
if [ -f "$PID_FILE" ]; then
  while read pid; do
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null
      echo "   Stopped PID: $pid"
    fi
  done < "$PID_FILE"
  rm "$PID_FILE"
fi

sleep 1

# ── Force kill any remaining processes on our ports ──────────────
for port in 8000 8080 5173; do
  PIDS=$(lsof -ti tcp:$port 2>/dev/null)
  if [ -n "$PIDS" ]; then
    echo "$PIDS" | xargs kill -9 2>/dev/null
    echo "   Force stopped port $port"
  fi
done

echo ""
echo "✅ All services stopped!"
