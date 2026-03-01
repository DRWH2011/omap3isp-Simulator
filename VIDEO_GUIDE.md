# Video Processing Guide

Complete guide for processing 360° equirectangular videos with ISP glitches.

## Quick Start

The fastest way to get started with the included cycling video:

```bash
./quick_glitch_video.sh
```

This processes `assets/05_cycling_jpKn9fRfGIU.mp4` with default settings (intensity 0.6, all effects).

## Video Processing Pipeline

The `glitch_video.sh` script automates the entire workflow:

1. **Extracts frames** from video to PPM format
2. **Processes each frame** through ISP glitch simulator
3. **Reassembles video** with H.264 encoding
4. **Preserves audio** from original (if present)
5. **Cleans up** temporary files

## Command Reference

### Basic Command

```bash
./glitch_video.sh [options] <input.mp4> <output.mp4>
```

### All Options

```
-i, --intensity <0.0-1.0>    Glitch intensity (default: 0.6)
-c, --chromatic              Enable chromatic shift only
-n, --noise                  Enable sensor noise only
-l, --latitude               Enable latitude bands only
-p, --poles                  Enable pole distortion only
-w, --wrap                   Enable edge wrap only
-a, --all                    Enable all effects (default)
-s, --seed <N>               Random seed base (varies per frame)
-f, --fps <N>                Override output FPS
-r, --resolution <WxH>       Scale to resolution (e.g., 1920x960)
-t, --start <time>           Start time (format: HH:MM:SS or seconds)
-d, --duration <time>        Duration to process
-k, --keep-frames            Keep intermediate frames in folder
-h, --help                   Show help
```

## Example Workflows

### Process Entire Video

```bash
# Full video with moderate glitch
./glitch_video.sh -i 0.6 -a input.mp4 output.mp4
```

### Process Short Clip

```bash
# 10 seconds starting at 5 second mark
./glitch_video.sh -t 00:00:05 -d 00:00:10 -i 0.7 -a input.mp4 clip.mp4

# Or using seconds
./glitch_video.sh -t 5 -d 10 -i 0.7 -a input.mp4 clip.mp4
```

### Speed Optimization

Processing is CPU-intensive. To speed up:

```bash
# Lower resolution (half size, 4x faster)
./glitch_video.sh -r 1920x960 -i 0.6 -a input.mp4 output.mp4

# Short test clip at low resolution
./glitch_video.sh -t 0 -d 5 -r 1280x640 -i 0.6 -a input.mp4 test.mp4
```

### Specific Effects

```bash
# Just chromatic aberration (subtle)
./glitch_video.sh -c -i 0.4 input.mp4 chromatic.mp4

# Latitude bands + edge wrap (360-specific)
./glitch_video.sh -l -w -i 0.6 input.mp4 bands.mp4

# Pole distortion + noise
./glitch_video.sh -p -n -i 0.7 input.mp4 poles.mp4
```

### Reproducible Glitches

```bash
# Use seed for reproducible results (still varies per frame)
./glitch_video.sh -s 42 -i 0.7 -a input.mp4 output.mp4

# Same seed = same output every time
./glitch_video.sh -s 12345 -i 0.6 -a input.mp4 reproducible.mp4
```

### Keep Intermediate Frames

```bash
# Save all processed frames for later re-encoding
./glitch_video.sh -k -i 0.7 -a input.mp4 output.mp4

# Frames saved to: frames_output/
```

## Demo Script

Generate 5 different glitch variations automatically:

```bash
./demo_video_glitches.sh
```

Creates:
- `1_subtle_chromatic.mp4` - Light chromatic aberration
- `2_latitude_bands.mp4` - Horizontal scan line effects
- `3_sensor_noise.mp4` - Random noise corruption
- `4_pole_distort.mp4` - Pole swirl effects
- `5_chaos.mp4` - Everything combined

All demos are 5-second clips at 1920x960 for quick comparison.

## Understanding Equirectangular Glitches

### Why 360° Videos Need Special Handling

Equirectangular videos have unique geometry:
- **Horizontal wrapping**: Left edge connects to right edge
- **Pole convergence**: Top/bottom edges converge at points
- **Latitude distortion**: Polar regions stretched, equator compressed

### Glitch Effects Explained

#### Chromatic Shift (`-c`)
- Displaces RGB channels separately
- Respects horizontal wrapping (seamless at edges)
- Intensity varies by latitude (stronger at equator)
- Creates rainbow fringing and color separation

#### Sensor Noise (`-n`)
- Random pixel corruption
- Mimics sensor defects and interference
- Intensity controls probability and amplitude

#### Latitude Bands (`-l`)
- Horizontal strips shifted left/right
- Wraps seamlessly at image edges
- Simulates scan line errors
- Perfect for 360° as it respects cylindrical mapping

#### Pole Distortion (`-p`)
- Swirl/distortion at top and bottom
- Exploits natural convergence points
- Creates vortex-like effects at poles

#### Edge Wrap (`-w`)
- Corrupts the vertical seam (left-right edge)
- Simulates stitching failures
- Blends or duplicates pixels at boundary

## Performance & Quality

### Processing Time

Approximate processing times (on modern CPU):

| Resolution | FPS | Duration | Intensity 0.6 | Intensity 0.9 |
|------------|-----|----------|---------------|---------------|
| 3840x1920 (4K) | 30 | 10s | ~15-20 min | ~20-30 min |
| 1920x960 (HD) | 30 | 10s | ~4-6 min | ~6-8 min |
| 1280x640 | 30 | 10s | ~2-3 min | ~3-4 min |

### Output Quality

The script uses high-quality encoding settings:
- **Codec**: H.264 (libx264)
- **CRF**: 18 (near-lossless)
- **Preset**: medium (good compression/speed balance)
- **Pixel format**: yuv420p (universal compatibility)
- **Audio**: AAC 192kbps (preserved from original)

### Optimization Tips

1. **Lower resolution first**: Test at 1920x960, upscale later if needed
2. **Process clips**: Use `-t` and `-d` to process segments
3. **Disable unused effects**: Specific flags faster than `-a`
4. **Adjust intensity**: Lower = faster processing
5. **Keep frames**: Use `-k` to avoid re-processing if you only want to re-encode

## Troubleshooting

### "ffmpeg not found"
```bash
sudo apt-get install ffmpeg
```

### "convert not found"
Not needed for video! Only required for image workflows.

### Video too large
Lower the CRF value in `glitch_video.sh` (line with `-crf 18`):
- CRF 18 = very high quality (~large file)
- CRF 23 = medium quality (default ffmpeg)
- CRF 28 = lower quality (smaller file)

### Processing too slow
- Use `-r 1920x960` or even `-r 1280x640`
- Process shorter clips with `-t` and `-d`
- Disable unused effects (use specific flags instead of `-a`)

### Out of disk space
The script uses temporary files (cleaned automatically):
- Frames: ~5-10 MB per frame
- 300 frames (10s @ 30fps) = ~1.5-3 GB temporary
- Use smaller resolution or shorter clips

### Frame numbering issues
If you see gaps in output, ensure input video doesn't have:
- Variable frame rate (convert to CFR first)
- Corrupt frames
- Unusual codecs (re-encode to H.264 first)

## Advanced: Custom Processing

### Manual Frame Processing

If you want more control:

```bash
# 1. Extract frames manually
mkdir frames
ffmpeg -i input.mp4 -f image2 frames/frame_%06d.ppm

# 2. Process frames with custom logic
for f in frames/frame_*.ppm; do
    ./isp_glitch_simulator -i 0.7 -a "$f" "glitched_$(basename $f)"
done

# 3. Reassemble
ffmpeg -framerate 30 -i glitched_frame_%06d.ppm -c:v libx264 -crf 18 output.mp4
```

### Vary Effects Per Frame

Edit `glitch_video.sh` to change intensity or effects based on frame number:

```bash
# Example: Increase intensity over time
FRAME_NUM=$((10#$frame_num))
DYNAMIC_INTENSITY=$(echo "scale=2; 0.3 + ($FRAME_NUM / $FRAME_COUNT) * 0.6" | bc)
./isp_glitch_simulator -i $DYNAMIC_INTENSITY ...
```

### Apply to Specific Frame Ranges

```bash
# Process only frames 100-200
for f in frames/frame_0001{0,1,2}*.ppm; do
    # your processing
done
```

## Integration Tips

### Batch Processing Multiple Videos

```bash
for video in *.mp4; do
    output="glitched_${video}"
    ./glitch_video.sh -i 0.6 -a "$video" "$output"
done
```

### Create Comparison Video

```bash
# Process with different intensities
./glitch_video.sh -i 0.3 -a input.mp4 low.mp4
./glitch_video.sh -i 0.6 -a input.mp4 mid.mp4
./glitch_video.sh -i 0.9 -a input.mp4 high.mp4

# Stack side-by-side (requires ffmpeg)
ffmpeg -i input.mp4 -i low.mp4 -i mid.mp4 -i high.mp4 \
  -filter_complex "[0:v][1:v][2:v][3:v]hstack=inputs=4[v]" \
  -map "[v]" comparison.mp4
```

### Extract Still Frames from Video Output

```bash
# Get frame at 5.5 seconds
ffmpeg -ss 00:00:05.5 -i glitched.mp4 -frames:v 1 frame.jpg
```

## See Also

- [README.md](README.md) - Complete documentation
- [QUICKSTART.md](QUICKSTART.md) - Quick reference
- Image examples: `./examples.sh input.ppm`
- Video demos: `./demo_video_glitches.sh`
