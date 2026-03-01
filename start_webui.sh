#!/bin/bash
# Start the interactive web UI

echo "Installing Python dependencies..."
pip install -q -r requirements.txt

echo ""
echo "════════════════════════════════════════════════════════════"
echo "  OMAP3 ISP Glitch Simulator - Interactive Web UI"
echo "════════════════════════════════════════════════════════════"
echo ""
echo "  Starting web server..."
echo ""

# Make sure simulator is compiled
if [ ! -f "./isp_glitch_simulator" ]; then
    echo "  Compiling simulator..."
    make
fi

# Make scripts executable
chmod +x *.sh

# Create folders
mkdir -p uploads outputs

echo "  Server starting at: http://localhost:5000"
echo ""
echo "  Open this URL in your browser!"
echo ""
echo "════════════════════════════════════════════════════════════"
echo ""

python3 glitch_webui.py
