#!/bin/bash

# VLM API Setup Script
# This script installs the required dependencies for VLM shoplifting detection

echo "=================================================="
echo "VLM API Setup - Installing Dependencies"
echo "=================================================="

# Check if we're in the project directory
if [ ! -f "config.py" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    exit 1
fi

echo ""
echo "📦 Installing requests library..."
echo ""

# Try to install using pip with --user flag
python3 -m pip install --user requests

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ requests library installed successfully"
else
    echo ""
    echo "⚠️  Installation failed. Trying alternative method..."
    
    # Try with --break-system-packages (not recommended but may be necessary)
    python3 -m pip install --break-system-packages requests
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "✅ requests library installed successfully"
    else
        echo ""
        echo "❌ Failed to install requests library"
        echo ""
        echo "Please try manually:"
        echo "  python3 -m pip install --user requests"
        echo ""
        exit 1
    fi
fi

echo ""
echo "=================================================="
echo "✅ Setup Complete!"
echo "=================================================="
echo ""
echo "Next steps:"
echo "  1. Test the integration: python3 test_vlm_api.py"
echo "  2. Start the server: python3 server.py"
echo "  3. Open browser: http://localhost:5000"
echo ""

