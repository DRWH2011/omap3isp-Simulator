# omap3isp-Simulator

OMAP3 ISP Simulator with Samsung Gear360 Equirectangular Glitch Effects

## Overview

This project simulates the OMAP3 Image Signal Processor (ISP) pipeline used in the Samsung Gear360 camera and applies controllable glitch effects specifically designed for 360-degree equirectangular images.

The simulator processes images through authentic ISP stages (gamma correction, noise filtering, CFA) and then applies glitch effects that respect the unique geometry of equirectangular projections.

Many of the effects are exposed as standalone operations; the command‑line program lets you choose any combination of them with flags, and the Python realtime demo includes an ``ISPGlitchProcessor`` class whose methods can be called individually.  This allows you to build custom pipelines or test a single glitch effect in isolation.

## Features

### ISP Pipeline Stages
- **Gamma Correction**: Uses OMAP3 gamma tables
- **Noise Filtering**: Applies sensor noise characteristics with glitch modulation
- **Color Filter Array (CFA)**: Simulates CFA artifacts with coefficient-based glitching

### Equirectangular Glitch Effects

1. **Chromatic Shift** (`-c`): Latitude-aware RGB channel displacement
   - Stronger at equator, respects horizontal wrapping
   
2. **Sensor Noise Bands** (`-n`): Random noise injection mimicking sensor defects

3. **Latitude Band Shifts** (`-l`): Horizontal slicing with seamless wrapping
   - Critical for 360 as it properly wraps at image edges

4. **Pole Distortion** (`-p`): Swirl effects at top/bottom poles
   - Exploits the natural convergence points of equirectangular projection

5. **Edge Wrap Artifacts** (`-w`): Seam corruption at the left/right boundary
   - Creates realistic stitching failures

## Building

### Prerequisites
- GCC compiler
- Make
- ImageMagick (for format conversion, optional)
- FFmpeg (for video processing)

### Compile

```bash
make
```

This creates the `isp_glitch_simulator` executable.

## Usage

### Image Processing

#### Basic Syntax

```bash
./isp_glitch_simulator [options] <input.ppm> <output.ppm>
```

### Options

- `-i, --intensity <0.0-1.0>` : Glitch intensity (default: 0.5)
- `-c, --chromatic` : Enable chromatic shift
- `-n, --noise` : Enable sensor noise bands
- `-l, --latitude` : Enable latitude band shifts
- `-p, --poles` : Enable pole distortion
- `-w, --wrap` : Enable edge wrap artifacts
- `-a, --all` : Enable all glitch effects
- `-s, --seed <N>` : Random seed for reproducibility
- `-h, --help` : Show help message

### Available ISP‑style Effects

The real-time Python demo supports the following glitches (all of them
can be enabled individually either via command‑line flags or through the web
interface, and each can be invoked separately via
``ISPGlitchProcessor.apply_effect(<name>, frame)``):

* `dead_pixels` – random black pixels
* `hot_pixels` – random white pixels
* `line_buffer` – repeat/zero/noise on random scanlines
* `sync_error` – horizontal shift mid‑frame
* `cfa_interpolation` – local color interpolation errors
* `bayer_pattern` – visible Bayer grid artefacts
* `lens_shading` – vignetting/fall‑off
* `white_balance` – color gain imbalance
* `color_matrix` – corrupt color conversion
* `gamma` – inverted gamma
* `auto_exposure` – sudden exposure jumps
* `dma` – blocky transfer artifacts
* `black_level` – constant offset errors
* `scaling` – coarse resized blocks

*Origin hardware*: these effects are modelled after failure modes seen in
the **OMAP3 ISP/CCDC pipeline** found on devices such as the Samsung Gear360
camera.  The code itself is generic and can be used with any video input,
but the naming and default behaviour are chosen to reflect OMAP3’s
characteristics.

### Examples

#### Maximum Glitch

```bash
./isp_glitch_simulator -i 0.9 -a input.ppm glitched.ppm
```

#### Subtle Effects

```bash
./isp_glitch_simulator -i 0.3 -c -l input.ppm subtle_glitch.ppm
```

#### Pole-focused Artifacts

```bash
./isp_glitch_simulator -i 0.7 -p -w input.ppm pole_glitch.ppm
```

#### Reproducible Glitch

```bash
./isp_glitch_simulator -i 0.6 -a -s 42 input.ppm output.ppm
```

## Image Format Conversion

The simulator uses PPM (P6) format for portability. Convert images using ImageMagick:

### Convert TO PPM (for input)

```bash
convert your_360_image.jpg input.ppm
```

### Convert FROM PPM (for output)

```bash
convert glitched.ppm glitched.jpg
```

### Full Workflow

```bash
# 1. Convert your 360 image
convert gear360_photo.jpg input.ppm

# 2. Apply glitch
./isp_glitch_simulator -i 0.7 -a input.ppm output.ppm

# 3. Convert back to JPEG
convert output.ppm gear360_glitched.jpg
```

## Video Processing

### Process 360° Videos

For equirectangular video files, use the video processing script:

```bash
./glitch_video.sh [options] <input.mp4> <output.mp4>
```

#### Video Options

All image glitch options are supported, plus:
- `-f, --fps <N>` : Override output FPS
- `-r, --resolution <WxH>` : Scale output (e.g., 1920x960 for faster processing)
- `-t, --start <time>` : Start at specific time (e.g., 00:00:10)
- `-d, --duration <time>` : Process only a duration (e.g., 00:00:05)
- `-k, --keep-frames` : Keep intermediate frames
- `-s, --seed <N>` : Base seed (varies per frame automatically)

#### Video Examples

```bash
# Quick glitch of the included cycling video
./quick_glitch_video.sh

# Full custom processing
./glitch_video.sh -i 0.7 -a assets/05_cycling_jpKn9fRfGIU.mp4 glitched.mp4

# Process 10 seconds at lower resolution for speed
./glitch_video.sh -t 00:00:05 -d 00:00:10 -r 1920x960 -i 0.6 -a input.mp4 output.mp4

# Chromatic aberration only
./glitch_video.sh -c -i 0.5 input.mp4 chromatic.mp4

# Reproducible glitch with seed (varies per frame)
./glitch_video.sh -s 42 -i 0.7 -a input.mp4 output.mp4
```

### How Video Processing Works

1. **Extract frames** using FFmpeg to PPM format
2. **Process each frame** through the ISP glitch simulator
3. **Reassemble video** with original audio (if present)
4. **Output high-quality** H.264 video

The script automatically:
- Preserves audio tracks
- Maintains original FPS (unless overridden)
- Handles equirectangular geometry per frame
- Cleans up temporary files

## Quick Test

Run the included test suite:

```bash
# Test image processing
make test

# Test video processing on the cycling video
./quick_glitch_video.sh
```

These generate test outputs you can immediately view.

## Technical Details

### Equirectangular Awareness

The glitch effects are specifically designed for 360° equirectangular images:

- **Horizontal Wrapping**: Effects at the left edge seamlessly connect to the right edge (longitude wraps at ±180°)
- **Pole Handling**: Special treatment for convergence points at top (90°N) and bottom (90°S)
- **Latitude-dependent Processing**: Effects scale based on latitude to account for projection distortion

### ISP Coefficient Tables

The simulator uses authentic OMAP3 ISP tables from the `omap3isp/` directory:
- `gamma_table.h`: Tone curve mapping
- `noise_filter_table.h`: Noise reduction coefficients
- `cfa_coef_table.h`: Color filter array interpolation weights

These have been modified to enhance glitch characteristics while maintaining ISP authenticity.

## File Structure

```
omap3isp-Simulator/
├── isp_glitch_simulator.c     # Main simulator code
├── isp_glitch_simulator       # Compiled binary
├── glitch_video.sh            # Video processing pipeline
├── quick_glitch_video.sh      # Quick video test
├── examples.sh                # Image examples generator
├── test.sh                    # Image test script
├── Makefile                   # Build configuration
├── README.md                  # This file
├── QUICKSTART.md              # Quick reference
├── assets/                    # Sample media
│   └── 05_cycling_jpKn9fRfGIU.mp4
└── omap3isp/                  # ISP coefficient tables
    ├── gamma_table.h
    ├── noise_filter_table.h
    ├── cfa_coef_table.h
    ├── luma_enhance_table.h
    └── ...
```

## Tips for Best Results

### Images
1. **Start with intensity 0.5-0.7** for balanced effects
2. **Use `-a` for chaotic results**, then refine with individual flags
3. **Experiment with seeds** to find your favorite glitch pattern
4. **Higher resolutions** (4K+) show more subtle artifacts
5. **Pole effects** are most visible in images with clear sky/ground

### Videos
1. **Test on short clips first** (use `-t` and `-d` options)
2. **Lower resolution speeds up processing** significantly (use `-r 1920x960`)
3. **Seeds create variation per frame** while maintaining consistency
4. **Latitude bands (`-l`) create scan-line effects** perfect for video
5. **Keep frames (`-k`)** if you want to re-encode with different settings

## License

Based on the OMAP3 ISP driver components:
- Copyright (C) 2006-2010 Nokia Corporation
- Copyright (C) 2007-2009 Texas Instruments, Inc.

Licensed under GPL v2. See individual source files for contributor details.

## Credits

Glitch simulator and equirectangular effects by OMAP3 ISP Simulator project.
Original ISP driver by Laurent Pinchart, Sakari Ailus, and contributors.