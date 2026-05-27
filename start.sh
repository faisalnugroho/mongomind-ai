#!/bin/bash
# MongoMind — Start the full stack
set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

# Load environment
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

echo "🧠 MongoMind — Starting..."
echo ""

# 1. Start MongoDB MCP Server
echo "📦 Starting MongoDB MCP Server on port ${MCP_SERVER_PORT:-3000}..."
if [ -n "$MONGODB_URI" ]; then
    npx -y mongodb-mcp-server \
        --transport http \
        --httpPort "${MCP_SERVER_PORT:-3000}" \
        --httpHost 127.0.0.1 &
    MCP_PID=$!
else
    echo "⚠️  MONGODB_URI not set — MCP server won't start."
    MCP_PID=""
fi

# 2. Start MongoMind backend
echo "🚀 Starting MongoMind API on port 8080..."
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8080 &
BACKEND_PID=$!

echo ""
echo "✅ MongoMind running!"
echo "   Frontend: http://localhost:8080"
echo "   API Docs: http://localhost:8080/docs"
echo ""

# Cleanup
trap "echo 'Shutting down...'; kill $BACKEND_PID 2>/dev/null; kill $MCP_PID 2>/dev/null; exit 0" SIGINT SIGTERM

wait
