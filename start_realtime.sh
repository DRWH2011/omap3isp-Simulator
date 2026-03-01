#!/bin/bash
# Start real-time ISP glitch demo

echo "Installing dependencies..."
pip install -q opencv-python numpy

echo ""
echo "════════════════════════════════════════════════════════════"
echo "  OMAP3 ISP Real-Time Hardware Glitch Simulator"
echo "════════════════════════════════════════════════════════════"
echo ""
echo "  Starting real-time processor..."
echo ""
echo "  Options:"
echo "    1) Process webcam (if available)"
echo "    2) Process cycling video"
echo "    3) Custom video file"
echo "    4) Launch with web UI (requires Flask & port forwarding)"
echo ""

read -p "Select option (1-3): " opt

case $opt in
    1)
        echo "Starting webcam..."
        python3 realtime_isp_glitch.py -i 0
        ;;
    2)
        echo "Processing cycling video..."
        python3 realtime_isp_glitch.py -i assets/05_cycling_jpKn9fRfGIU.mp4
        ;;
    4)
        echo "Launching with web UI (port 5000)..."
        python3 realtime_isp_glitch.py -i 0 --web
        ;;
    3)
        read -p "Enter video path: " video_path
        python3 realtime_isp_glitch.py -i "$video_path"
        ;;
    *)
        echo "Invalid option. Using cycling video..."
        python3 realtime_isp_glitch.py -i assets/05_cycling_jpKn9fRfGIU.mp4
        ;;
esac
