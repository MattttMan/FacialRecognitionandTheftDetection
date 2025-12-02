#!/bin/bash
# Quick start script for server on port 5001 (avoids AirPlay conflict)

echo "🚀 Starting Person Tracker Server on port 5001..."
echo "   (Port 5001 avoids macOS AirPlay conflict on port 5000)"
echo ""

python server.py --host 0.0.0.0 --port 5001
