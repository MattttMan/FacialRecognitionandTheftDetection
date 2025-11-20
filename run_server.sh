#!/bin/bash
# Run server for Person Tracking System

cd "$(dirname "$0")"
source venv/bin/activate

# Default port 5000, can override with: ./run_server.sh 8080
PORT=${1:-5000}
HOST=${2:-0.0.0.0}

echo "Starting Person Tracking Server..."
echo "Server will be available at: http://$HOST:$PORT"
echo "Press Ctrl+C to stop"
echo ""

python server.py $PORT $HOST

