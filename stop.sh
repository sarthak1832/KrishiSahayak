#!/bin/bash

PROJECT_DIR="$HOME/Desktop/krishisahayak"
PID_FILE="$PROJECT_DIR/.pids"

echo "🛑 Stopping KrishiSahayak..."

# ── Kill by saved PIDs ───────────────────────────────────────────
if [ -f "$PID_FILE" ]; then
  while read pid; do
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid"
      echo "   Stopped PID: $pid"
    fi
  done < "$PID_FILE"
  rm "$PID_FILE"
fi

# ── Force kill any remaining processes on our ports ──────────────
for port in 8000 8080 5173; do
  pid=$(lsof -ti tcp:$port 2>/dev/null)
  if [ -n "$pid" ]; then
    kill -9 $pid 2>/dev/null
    echo "   Force stopped port $port (PID: $pid)"
  fi
done

echo ""
echo "✅ All services stopped!"
