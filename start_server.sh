#!/bin/bash
# Start Retail Security System Server

PORT=${1:-5001}

echo "🛡️  Starting Retail Security System on port $PORT..."

# Kill any existing servers
echo "Stopping existing servers..."
pkill -9 -f "python.*server.py" 2>/dev/null
sleep 2

# Activate virtual environment
cd "$(dirname "$0")"
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✓ Virtual environment activated"
else
    echo "⚠ Warning: Virtual environment not found"
fi

# Start server
echo "Starting server..."
python3 server.py $PORT



