#!/bin/bash
# Quick video glitch - process the assets video with default settings

set -e

INPUT="assets/05_cycling_jpKn9fRfGIU.mp4"
OUTPUT="glitched_cycling.mp4"

if [ ! -f "$INPUT" ]; then
    echo "Error: Video not found at $INPUT"
    exit 1
fi

echo "Quick glitch: Processing cycling video with intensity 0.6, all effects..."
echo ""

./glitch_video.sh -i 0.6 -a "$INPUT" "$OUTPUT"

echo ""
echo "Done! Output: $OUTPUT"
echo ""
echo "For more control, use:"
echo "  ./glitch_video.sh --help"
