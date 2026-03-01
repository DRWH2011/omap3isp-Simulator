#!/bin/bash
# Test script for ISP Glitch Simulator

echo "=== OMAP3 ISP Glitch Simulator Test ==="
echo ""

# Check if binary exists
if [ ! -f "./isp_glitch_simulator" ]; then
    echo "Error: isp_glitch_simulator not found. Run 'make' first."
    exit 1
fi

# Show help
echo "1. Testing --help flag:"
echo "------------------------"
./isp_glitch_simulator --help
echo ""

# Create a simple test PPM image (small gradient)
echo "2. Creating test 360x180 gradient image..."
cat > test_input.ppm << 'EOF'
P6
360 180
255
EOF

# Generate gradient pixels (simple blue to red)
for y in $(seq 0 179); do
    for x in $(seq 0 359); do
        # Red increases left to right
        r=$((x * 255 / 359))
        # Green varies with y
        g=$((y * 255 / 179))
        # Blue decreases left to right
        b=$((255 - r))
        printf "\\x$(printf '%02x' $r)\\x$(printf '%02x' $g)\\x$(printf '%02x' $b)"
    done
done >> test_input.ppm

echo "Test image created: test_input.ppm (360x180)"
echo ""

# Test the simulator with moderate glitch
echo "3. Running simulator with all glitches (intensity 0.6)..."
./isp_glitch_simulator -i 0.6 -a -s 12345 test_input.ppm test_output.ppm

echo ""
if [ -f "test_output.ppm" ]; then
    echo "✓ Success! Output created: test_output.ppm"
    ls -lh test_*.ppm
    echo ""
    echo "To view, convert to JPEG:"
    echo "  convert test_output.ppm test_output.jpg"
else
    echo "✗ Error: Output file not created"
    exit 1
fi

echo ""
echo "=== Test Complete ==="
