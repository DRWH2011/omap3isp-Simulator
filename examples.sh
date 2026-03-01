#!/bin/bash
# Quick start example for OMAP3 ISP Glitch Simulator
# This script demonstrates common usage patterns

echo "=== OMAP3 ISP Glitch Simulator - Quick Examples ==="
echo ""
echo "Make sure you have:"
echo "  1. Compiled: make"
echo "  2. Input image in PPM format"
echo ""
echo "Convert your 360 image to PPM:"
echo "  convert your_360_photo.jpg input.ppm"
echo ""
echo "---"
echo ""

INPUT="${1:-input.ppm}"
OUTPUT_DIR="glitched_outputs"

if [ ! -f "$INPUT" ]; then
    echo "Usage: $0 <input.ppm>"
    echo ""
    echo "No input file specified. Please provide a PPM image."
    echo "Example: $0 my_gear360.ppm"
    exit 1
fi

mkdir -p "$OUTPUT_DIR"

echo "Processing: $INPUT"
echo "Output directory: $OUTPUT_DIR"
echo ""

# Example 1: Subtle chromatic aberration
echo "1. Subtle chromatic shift (intensity 0.3)..."
./isp_glitch_simulator -i 0.3 -c "$INPUT" "$OUTPUT_DIR/subtle_chromatic.ppm"

# Example 2: Latitude bands (360-specific)
echo "2. Latitude band glitches (intensity 0.5)..."
./isp_glitch_simulator -i 0.5 -l -w "$INPUT" "$OUTPUT_DIR/latitude_bands.ppm"

# Example 3: Pole distortion
echo "3. Pole distortion effects (intensity 0.7)..."
./isp_glitch_simulator -i 0.7 -p -c "$INPUT" "$OUTPUT_DIR/pole_distort.ppm"

# Example 4: Heavy sensor corruption
echo "4. Heavy sensor noise (intensity 0.8)..."
./isp_glitch_simulator -i 0.8 -n -c -l "$INPUT" "$OUTPUT_DIR/sensor_noise.ppm"

# Example 5: Complete chaos
echo "5. Maximum chaos - all effects (intensity 0.9)..."
./isp_glitch_simulator -i 0.9 -a "$INPUT" "$OUTPUT_DIR/chaos.ppm"

# Example 6: Reproducible glitch with seed
echo "6. Reproducible glitch (seed=42, intensity 0.6)..."
./isp_glitch_simulator -i 0.6 -a -s 42 "$INPUT" "$OUTPUT_DIR/seed_42.ppm"

echo ""
echo "✓ All examples complete!"
echo ""
echo "Files created in: $OUTPUT_DIR/"
ls -lh "$OUTPUT_DIR/"
echo ""
echo "Convert to JPEG for viewing:"
echo "  for f in $OUTPUT_DIR/*.ppm; do convert \"\$f\" \"\${f%.ppm}.jpg\"; done"
echo ""
echo "Or view individual files:"
echo "  convert $OUTPUT_DIR/chaos.ppm $OUTPUT_DIR/chaos.jpg"
