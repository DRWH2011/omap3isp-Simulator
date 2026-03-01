# Desktop Setup Guide

Quick guide to run the OMAP3 ISP Glitch Simulator on your local desktop machine.

## Step 1: Get the Code on Your Desktop

### Option A: Clone from GitHub
```bash
git clone https://github.com/DRWH2011/omap3isp-Simulator.git
cd omap3isp-Simulator
```

### Option B: Download ZIP
1. Go to https://github.com/DRWH2011/omap3isp-Simulator
2. Click "Code" → "Download ZIP"
3. Extract and open terminal in that folder

## Step 2: Install Dependencies

### Ubuntu/Debian Linux:
```bash
sudo apt-get update
sudo apt-get install -y build-essential ffmpeg bc python3-pip
pip3 install opencv-python numpy flask
```

### macOS:
```bash
brew install ffmpeg bc
pip3 install opencv-python numpy flask
```

### Windows:
1. Install Python from https://www.python.org/downloads/
2. Install Git Bash or WSL
3. In terminal:
```bash
pip install opencv-python numpy flask
```
4. Download ffmpeg from https://ffmpeg.org/download.html and add to PATH

## Step 3: Build
```bash
make
```

## Step 4: Run Real-Time Glitch Simulator

### Interactive with Live Controls (Recommended):
```bash
python3 realtime_isp_glitch.py -i assets/05_cycling_jpKn9fRfGIU.mp4
```

This opens **two windows**:
- **Video preview**: Shows original and glitched video side-by-side
- **Control panel**: Sliders to adjust each ISP effect in real-time

### Controls:
- Adjust sliders to enable/disable effects
- Press `q` to quit
- Press `s` to save screenshot

### Process and Save Video:
```bash
# Quick test (5 seconds, lower resolution)
./glitch_video.sh -t 2 -d 5 -r 1280x640 --all -i 0.7 \
    assets/05_cycling_jpKn9fRfGIU.mp4 output.mp4

# Full quality
./glitch_video.sh --all -i 0.7 assets/05_cycling_jpKn9fRfGIU.mp4 output.mp4
```

## Step 5: Use Webcam (Optional)
```bash
python3 realtime_isp_glitch.py -i 0
```

## Troubleshooting

### "Qt platform plugin" error
Your system doesn't have a display. This tool requires a desktop environment with X11/Wayland.

### "ffmpeg not found"
Install ffmpeg using your package manager (see Step 2).

### "OpenCV import error"
```bash
pip3 install --upgrade opencv-python
```

### Slow performance
- Lower the video resolution: use `-r 1280x640` flag
- Process shorter clips: use `-t` and `-d` flags
- Reduce intensity

## What You Get

### Real-Time Mode
- Live video processing with instant feedback
- Interactive sliders for 14 authentic OMAP3 ISP glitches
- 30+ FPS on modern hardware

### ISP Hardware Glitches Available:
1. **Dead Pixels** - Stuck sensor pixels (black)
2. **Hot Pixels** - Stuck sensor pixels (white)  
3. **Line Buffer** - Horizontal line corruption
4. **Sync Error** - Frame synchronization failures
5. **CFA Interpolation** - Demosaicing artifacts
6. **Bayer Pattern** - Visible raw sensor grid
7. **Lens Shading** - Vignetting/dark corners
8. **White Balance** - Color cast errors
9. **Color Matrix** - Hue shift corruption
10. **Gamma** - Tone curve failures
11. **Auto Exposure** - Over/underexposure
12. **DMA Corruption** - Memory transfer errors
13. **Black Level** - Black point offset errors
14. **Scaling** - Resizer artifacts

All based on authentic OMAP3 ISP pipeline failures!

## Performance Tips

- **4K video**: ~10-30 FPS real-time depending on CPU
- **1080p video**: 30+ FPS on most modern machines
- **Webcam**: 30+ FPS easily

For faster processing:
1. Lower resolution with `-r` flag
2. Disable unused effects
3. Reduce intensity

## Next Steps

Explore the scripts:
- `realtime_isp_glitch.py` - Real-time processing
- `glitch_video.sh` - Batch video processing  
- `isp_hardware_glitch` - Single frame CLI tool
- `start_webui.sh` - Web interface (browser-based)

Enjoy glitching! 🎨
