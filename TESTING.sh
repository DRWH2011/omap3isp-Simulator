#!/bin/bash
# TESTING GUIDE - Step-by-step instructions to test the ISP Glitch Simulator
# Run this script: bash TESTING.sh

echo "════════════════════════════════════════════════════════════════"
echo "  OMAP3 ISP Glitch Simulator - Testing Guide"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Function to check command exists
check_command() {
    if command -v "$1" &> /dev/null; then
        echo "✓ $1 found"
        return 0
    else
        echo "✗ $1 NOT FOUND"
        return 1
    fi
}

# Step 1: Check Dependencies
echo "Step 1: Checking dependencies..."
echo "────────────────────────────────────────────────────────────────"
DEPS_OK=1

check_command gcc || DEPS_OK=0
check_command make || DEPS_OK=0
check_command ffmpeg || { echo "  Install: sudo apt-get install ffmpeg"; DEPS_OK=0; }
check_command convert || { echo "  Install: sudo apt-get install imagemagick (optional)"; }

echo ""

if [ $DEPS_OK -eq 0 ]; then
    echo "⚠ Missing required dependencies. Install them first."
    exit 1
fi

# Step 2: Check if compiled
echo "Step 2: Checking if simulator is compiled..."
echo "────────────────────────────────────────────────────────────────"
if [ ! -f "./isp_glitch_simulator" ]; then
    echo "✗ Simulator not compiled yet"
    echo "  Compiling now..."
    make
    if [ $? -eq 0 ]; then
        echo "✓ Compilation successful"
    else
        echo "✗ Compilation failed"
        exit 1
    fi
else
    echo "✓ Simulator already compiled"
fi
echo ""

# Step 3: Make scripts executable
echo "Step 3: Making scripts executable..."
echo "────────────────────────────────────────────────────────────────"
chmod +x *.sh 2>/dev/null
echo "✓ Scripts are now executable"
echo ""

# Step 4: Check video exists
echo "Step 4: Checking for test video..."
echo "────────────────────────────────────────────────────────────────"
if [ -f "assets/05_cycling_jpKn9fRfGIU.mp4" ]; then
    echo "✓ Video found: assets/05_cycling_jpKn9fRfGIU.mp4"
    VIDEO_INFO=$(ffprobe -v error -show_entries format=duration,size -show_entries stream=width,height,r_frame_rate -of default=noprint_wrappers=1 "assets/05_cycling_jpKn9fRfGIU.mp4" 2>&1 | grep -E 'width|height|r_frame_rate|duration|size')
    echo "  Info:"
    echo "$VIDEO_INFO" | sed 's/^/    /'
else
    echo "✗ Video not found at assets/05_cycling_jpKn9fRfGIU.mp4"
fi
echo ""

# Step 5: Test options
echo "Step 5: Available tests..."
echo "────────────────────────────────────────────────────────────────"
echo ""
echo "Choose a test to run:"
echo ""
echo "  1) Quick video test (5 seconds, low resolution - FASTEST)"
echo "     ./glitch_video.sh -t 2 -d 5 -r 1280x640 -i 0.6 -a \\"
echo "        assets/05_cycling_jpKn9fRfGIU.mp4 quick_test.mp4"
echo ""
echo "  2) Demo video test (default settings)"
echo "     ./quick_glitch_video.sh"
echo ""
echo "  3) Multiple variations (creates 5 glitch styles)"
echo "     ./demo_video_glitches.sh"
echo ""
echo "  4) Full quality test (slower, full resolution)"
echo "     ./glitch_video.sh -i 0.7 -a assets/05_cycling_jpKn9fRfGIU.mp4 output.mp4"
echo ""
echo "  5) Test specific effects:"
echo "     ./glitch_video.sh -t 2 -d 5 -r 1920x960 -c -i 0.5 \\"
echo "        assets/05_cycling_jpKn9fRfGIU.mp4 chromatic_test.mp4"
echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Recommended for first test: Option 1 (quick test)"
echo ""
read -p "Run quick test now? (y/n): " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "Running quick test..."
    echo "────────────────────────────────────────────────────────────────"
    ./glitch_video.sh -t 2 -d 5 -r 1280x640 -i 0.6 -a \
        assets/05_cycling_jpKn9fRfGIU.mp4 quick_test.mp4
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        echo "✓ Success! Test video created: quick_test.mp4"
        echo "════════════════════════════════════════════════════════════════"
        ls -lh quick_test.mp4
    fi
else
    echo "Skipped. Run any command above manually."
fi

echo ""
echo "For more options, see:"
echo "  ./glitch_video.sh --help"
echo "  cat VIDEO_GUIDE.md"
