#!/bin/bash
# KrishiSahayak - One-time Database Setup
# Run this ONCE to start PostgreSQL and create the database.
#
# Usage:  bash setup-db.sh
#         (use sudo only if your PostgreSQL requires it)

# ── Detect psql location ──────────────────────────────────────
if command -v psql &>/dev/null; then
  PSQL="psql"
elif [ -x "/Library/PostgreSQL/15/bin/psql" ]; then
  PSQL="/Library/PostgreSQL/15/bin/psql"
  export PATH="/Library/PostgreSQL/15/bin:$PATH"
elif [ -x "/opt/homebrew/bin/psql" ]; then
  PSQL="/opt/homebrew/bin/psql"
elif [ -x "/usr/local/bin/psql" ]; then
  PSQL="/usr/local/bin/psql"
else
  echo "❌ psql not found! Install PostgreSQL first:"
  echo "   brew install postgresql@15"
  echo "   brew services start postgresql@15"
  exit 1
fi

echo "🔧 KrishiSahayak - PostgreSQL Setup"
echo "======================================="
echo "   Using: $PSQL"

# ── Start PostgreSQL if not running ────────────────────────────
echo ""
echo "▶️  Checking PostgreSQL..."

# Check if PostgreSQL is running
if ! $PSQL -U "$USER" -d postgres -c "SELECT 1" &>/dev/null && \
   ! $PSQL -U postgres -d postgres -c "SELECT 1" &>/dev/null; then
  echo "   PostgreSQL not running. Trying to start..."

  # Try Homebrew first
  if command -v brew &>/dev/null; then
    brew services start postgresql@15 2>/dev/null || brew services start postgresql 2>/dev/null
    echo "   Started via Homebrew."
  # Try launchctl (EDB installer)
  elif [ -f /Library/LaunchDaemons/postgresql-15.plist ]; then
    sudo launchctl load -w /Library/LaunchDaemons/postgresql-15.plist 2>/dev/null || true
    echo "   Started via launchctl."
  else
    echo "   ❌ Could not start PostgreSQL. Start it manually:"
    echo "      brew services start postgresql@15"
    exit 1
  fi

  # Wait for PostgreSQL to be ready
  echo "   Waiting for PostgreSQL to be ready..."
  for i in {1..15}; do
    if $PSQL -U "$USER" -d postgres -c "SELECT 1" &>/dev/null || \
       $PSQL -U postgres -d postgres -c "SELECT 1" &>/dev/null; then
      echo "   ✅ PostgreSQL is running!"
      break
    fi
    if [ $i -eq 15 ]; then
      echo "   ❌ PostgreSQL did not start in time."
      exit 1
    fi
    sleep 2
  done
else
  echo "   ✅ PostgreSQL is already running!"
fi

# ── Detect which user can run psql ─────────────────────────────
# Homebrew uses current user, EDB installer uses 'postgres' user
if $PSQL -U "$USER" -d postgres -c "SELECT 1" &>/dev/null; then
  PG_USER="$USER"
elif $PSQL -U postgres -d postgres -c "SELECT 1" &>/dev/null; then
  PG_USER="postgres"
else
  echo "   ❌ Cannot connect to PostgreSQL with user '$USER' or 'postgres'."
  exit 1
fi
echo "   Connected as: $PG_USER"

# ── Create user and database ──────────────────────────────────
echo ""
echo "📦 Creating database user 'krishiuser'..."
if $PSQL -U "$PG_USER" -d postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='krishiuser'" | grep -q 1; then
  echo "   ℹ️  User 'krishiuser' already exists."
else
  $PSQL -U "$PG_USER" -d postgres -c "CREATE USER krishiuser WITH PASSWORD 'krishi123';"
  echo "   ✅ User created."
fi

echo ""
echo "📦 Creating database 'krishisahayak'..."
if $PSQL -U "$PG_USER" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='krishisahayak'" | grep -q 1; then
  echo "   ℹ️  Database 'krishisahayak' already exists."
else
  $PSQL -U "$PG_USER" -d postgres -c "CREATE DATABASE krishisahayak OWNER krishiuser;"
  echo "   ✅ Database created."
fi

# Grant privileges
$PSQL -U "$PG_USER" -d postgres -c "GRANT ALL PRIVILEGES ON DATABASE krishisahayak TO krishiuser;" 2>/dev/null

# ── Done ──────────────────────────────────────────────────────
echo ""
echo "✅ Database setup complete!"
echo ""
echo "   Next: export your Gemini API key and start the app:"
echo "   export GEMINI_API_KEY=\"your-key-here\""
echo "   ./start.sh"
echo ""
