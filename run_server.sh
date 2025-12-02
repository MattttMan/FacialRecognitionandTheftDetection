#!/bin/bash
# Run server for Person Tracking System

cd "$(dirname "$0")"
source venv/bin/activate

# Default port 8080 (5000 is often used by AirPlay on macOS), can override with: ./run_server.sh 5000
PORT=${1:-8080}
HOST=${2:-0.0.0.0}

# Check if port is in use
if lsof -ti:$PORT > /dev/null 2>&1; then
    echo "⚠️  Port $PORT is already in use!"
    echo "   Trying to free the port..."
    lsof -ti:$PORT | xargs kill -9 2>/dev/null
    sleep 1
    if lsof -ti:$PORT > /dev/null 2>&1; then
        echo "   ❌ Could not free port $PORT. Please stop the process using it manually."
        echo "   Or use a different port: ./run_server.sh 8081"
        exit 1
    else
        echo "   ✓ Port freed successfully"
    fi
fi

echo "Starting Person Tracking Server..."
echo "Server will be available at: http://$HOST:$PORT"
echo "Press Ctrl+C to stop"
echo ""

python server.py $PORT $HOST

