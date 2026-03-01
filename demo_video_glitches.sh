#!/bin/bash
# Demonstration of various video glitch styles on the cycling video
# Creates multiple output variations

set -e

INPUT="assets/05_cycling_jpKn9fRfGIU.mp4"
OUTPUT_DIR="glitched_videos"

if [ ! -f "$INPUT" ]; then
    echo "Error: Video not found at $INPUT"
    exit 1
fi

if [ ! -f "./isp_glitch_simulator" ]; then
    echo "Error: Simulator not compiled. Run 'make' first."
    exit 1
fi

mkdir -p "$OUTPUT_DIR"

echo "=== Video Glitch Demonstrations ==="
echo ""
echo "Processing 5-second clips from cycling video..."
echo "This will create 5 different glitch variations"
echo ""

# Common params: process 5 seconds starting at 2s, lower resolution for speed
COMMON_OPTS="-t 00:00:02 -d 00:00:05 -r 1920x960"

echo "1/5: Subtle chromatic aberration..."
./glitch_video.sh $COMMON_OPTS -i 0.4 -c "$INPUT" "$OUTPUT_DIR/1_subtle_chromatic.mp4"

echo "2/5: Latitude band glitches..."
./glitch_video.sh $COMMON_OPTS -i 0.6 -l -w "$INPUT" "$OUTPUT_DIR/2_latitude_bands.mp4"

echo "3/5: Sensor noise corruption..."
./glitch_video.sh $COMMON_OPTS -i 0.7 -n -c "$INPUT" "$OUTPUT_DIR/3_sensor_noise.mp4"

echo "4/5: Pole distortion effects..."
./glitch_video.sh $COMMON_OPTS -i 0.5 -p -w "$INPUT" "$OUTPUT_DIR/4_pole_distort.mp4"

echo "5/5: Maximum chaos - all effects..."
./glitch_video.sh $COMMON_OPTS -i 0.8 -a "$INPUT" "$OUTPUT_DIR/5_chaos.mp4"

echo ""
echo "✓ Complete! All variations saved to: $OUTPUT_DIR/"
ls -lh "$OUTPUT_DIR/"
echo ""
echo "Compare the different glitch styles side-by-side!"
