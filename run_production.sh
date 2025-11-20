#!/bin/bash
# Production server startup script for Retail Security System

echo "🛡️  Starting Retail Security System..."

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✓ Virtual environment activated"
else
    echo "⚠ Warning: Virtual environment not found"
fi

# Kill any existing servers
echo "Cleaning up existing servers..."
pkill -f "python.*server.py" 2>/dev/null
pkill -f "gunicorn" 2>/dev/null
sleep 2

# Check if gunicorn is installed
if ! command -v gunicorn &> /dev/null; then
    echo "Installing gunicorn..."
    pip install gunicorn
fi

# Start server with gunicorn (production)
PORT=${1:-5001}
WORKERS=${2:-2}

echo "Starting server on port $PORT with $WORKERS workers..."
gunicorn --bind 0.0.0.0:$PORT \
    --workers $WORKERS \
    --threads 2 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    server:app

# Fallback to Flask dev server if gunicorn fails
if [ $? -ne 0 ]; then
    echo "Gunicorn failed, starting Flask dev server..."
    python3 server.py $PORT
fi



