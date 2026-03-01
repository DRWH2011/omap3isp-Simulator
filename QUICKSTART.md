# Quick Reference: OMAP3 ISP Glitch Simulator

## Build
```bash
make
```

## Image Processing

### Basic Usage
```bash
./isp_glitch_simulator -i <intensity> [options] input.ppm output.ppm
```

## Video Processing

### Basic Usage
```bash
./glitch_video.sh -i <intensity> [options] input.mp4 output.mp4
```

### Quick Start
```bash
# Process the included cycling video
./quick_glitch_video.sh

# Custom settings
./glitch_video.sh -i 0.7 -a assets/05_cycling_jpKn9fRfGIU.mp4 output.mp4
```

### Video Options
| Flag | Description |
|------|-------------|
| `-t <time>` | Start time (e.g., 00:00:10) |
| `-d <time>` | Duration (e.g., 00:00:05) |
| `-r <WxH>` | Scale resolution (e.g., 1920x960) |
| `-f <N>` | Override FPS |
| `-k` | Keep intermediate frames |
| `-s <N>` | Base random seed |

### Speed Tips
```bash
# Process short clip at lower resolution for speed
./glitch_video.sh -t 00:00:02 -d 00:00:05 -r 1920x960 -i 0.6 -a input.mp4 test.mp4
```

## Glitch Effects

| Flag | Effect | Description |
|------|--------|-------------|
| `-c` | Chromatic Shift | RGB channel displacement (respects 360° wrapping) |
| `-n` | Sensor Noise | Random pixel corruption |
| `-l` | Latitude Bands | Horizontal strips with seamless wrapping |
| `-p` | Pole Distortion | Swirl effects at top/bottom poles |
| `-w` | Edge Wrap | Seam artifacts at left/right boundary |
| `-a` | All Effects | Enable everything |

## Intensity Guide

- `0.0-0.3`: Subtle, barely noticeable
- `0.3-0.5`: Light glitching
- `0.5-0.7`: Moderate, visible effects
- `0.7-0.9`: Heavy corruption
- `0.9-1.0`: Extreme chaos

## Quick Commands

### Convert to PPM
```bash
convert image.jpg image.ppm
```

### Apply Moderate Glitch
```bash
./isp_glitch_simulator -i 0.6 -a image.ppm glitched.ppm
```

### Convert Back to JPEG
```bash
convert glitched.ppm glitched.jpg
```

### One-liner Pipeline
```bash
convert input.jpg temp.ppm && \
./isp_glitch_simulator -i 0.7 -a temp.ppm out.ppm && \
convert out.ppm output.jpg && rm temp.ppm out.ppm
```

## Tips for 360° Images

1. **Horizontal wrapping is automatic** - effects seamlessly wrap at image edges
2. **Use `-l` for latitude bands** - creates realistic sensor scan line errors
3. **Use `-p` for pole effects** - exploits convergence points in equirectangular projection
4. **Combine `-w` with other effects** - creates convincing stitching failures
5. **Start with `-a -i 0.6`** - good default for exploration

## Common Workflows

### Artistic Glitch
```bash
./isp_glitch_simulator -i 0.5 -c -l -w input.ppm artistic.ppm
```

### Technical Corruption
```bash
./isp_glitch_simulator -i 0.7 -n -p input.ppm corrupt.ppm
```

### Reproducible
```bash
./isp_glitch_simulator -i 0.6 -a -s 12345 input.ppm output.ppm
```

## Testing
```bash
# Test image processing
make test

# Test video processing
./quick_glitch_video.sh

# Multiple video variations
./demo_video_glitches.sh
```

## Performance Notes

### Image Processing
- 4K image: ~0.5-2 seconds per frame
- Depends on intensity and enabled effects

### Video Processing
- 4K 30fps video: ~1-3 minutes per second of footage
- Lower resolution significantly faster (use `-r 1920x960`)
- Process short clips first to test settings

