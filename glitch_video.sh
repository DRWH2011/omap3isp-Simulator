#!/bin/bash
# OMAP3 ISP Glitch Video Processor
# Process equirectangular 360° videos with ISP glitches frame-by-frame

set -e

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default parameters
INTENSITY=0.6
GLITCH_FLAGS="-a"
FPS=""
RESOLUTION=""
START_TIME=""
DURATION=""
KEEP_FRAMES=0
SEED=""

# Usage
usage() {
    cat << EOF
${BLUE}OMAP3 ISP Glitch Video Processor${NC}
Process equirectangular 360° videos with ISP glitches

${YELLOW}Usage:${NC}
  $0 [options] <input_video> <output_video>

${YELLOW}Options:${NC}
  -i, --intensity <0.0-1.0>    Glitch intensity (default: 0.6)
  -c, --chromatic              Enable chromatic shift only
  -n, --noise                  Enable sensor noise only
  -l, --latitude               Enable latitude bands only
  -p, --poles                  Enable pole distortion only
  -w, --wrap                   Enable edge wrap only
  -a, --all                    Enable all effects (default)
  -s, --seed <N>               Random seed (changes per frame if not set)
  -f, --fps <N>                Override output FPS
  -r, --resolution <WxH>       Scale to resolution (e.g., 1920x960)
  -t, --start <time>           Start time (e.g., 00:00:10)
  -d, --duration <time>        Duration to process (e.g., 00:00:05)
  -k, --keep-frames            Keep intermediate frames
  -h, --help                   Show this help

${YELLOW}Examples:${NC}
  # Basic glitch with default settings
  $0 input.mp4 glitched.mp4

  # Heavy glitch with all effects
  $0 -i 0.9 -a input.mp4 chaos.mp4

  # Process 10 seconds starting at 5s mark
  $0 -t 00:00:05 -d 00:00:10 -i 0.7 input.mp4 clip.mp4

  # Chromatic aberration only, lower resolution for speed
  $0 -c -r 1920x960 input.mp4 chromatic.mp4

  # Reproducible glitch with seed
  $0 -i 0.6 -a -s 42 input.mp4 output.mp4

${YELLOW}Requirements:${NC}
  - ffmpeg
  - isp_glitch_simulator (compiled)
  - ImageMagick (convert)

EOF
    exit 0
}

# Check dependencies
check_deps() {
    local missing=0
    
    if ! command -v ffmpeg &> /dev/null; then
        echo -e "${RED}Error: ffmpeg not found. Install with: apt-get install ffmpeg${NC}"
        missing=1
    fi
    
    if ! command -v convert &> /dev/null; then
        echo -e "${RED}Error: ImageMagick not found. Install with: apt-get install imagemagick${NC}"
        missing=1
    fi
    
    if [ ! -f "./isp_glitch_simulator" ]; then
        echo -e "${RED}Error: isp_glitch_simulator not found. Run 'make' first.${NC}"
        missing=1
    fi
    
    if [ $missing -eq 1 ]; then
        exit 1
    fi
}

# Parse arguments
GLITCH_FLAGS=""
while [[ $# -gt 0 ]]; do
    case $1 in
        -i|--intensity)
            INTENSITY="$2"
            shift 2
            ;;
        -c|--chromatic)
            GLITCH_FLAGS="$GLITCH_FLAGS -c"
            shift
            ;;
        -n|--noise)
            GLITCH_FLAGS="$GLITCH_FLAGS -n"
            shift
            ;;
        -l|--latitude)
            GLITCH_FLAGS="$GLITCH_FLAGS -l"
            shift
            ;;
        -p|--poles)
            GLITCH_FLAGS="$GLITCH_FLAGS -p"
            shift
            ;;
        -w|--wrap)
            GLITCH_FLAGS="$GLITCH_FLAGS -w"
            shift
            ;;
        -a|--all)
            GLITCH_FLAGS="$GLITCH_FLAGS -a"
            shift
            ;;
        -s|--seed)
            SEED="$2"
            shift 2
            ;;
        -f|--fps)
            FPS="$2"
            shift 2
            ;;
        -r|--resolution)
            RESOLUTION="$2"
            shift 2
            ;;
        -t|--start)
            START_TIME="$2"
            shift 2
            ;;
        -d|--duration)
            DURATION="$2"
            shift 2
            ;;
        -k|--keep-frames)
            KEEP_FRAMES=1
            shift
            ;;
        -h|--help)
            usage
            ;;
        -*)
            echo -e "${RED}Unknown option: $1${NC}"
            usage
            ;;
        *)
            if [ -z "$INPUT_VIDEO" ]; then
                INPUT_VIDEO="$1"
            elif [ -z "$OUTPUT_VIDEO" ]; then
                OUTPUT_VIDEO="$1"
            else
                echo -e "${RED}Too many arguments${NC}"
                usage
            fi
            shift
            ;;
    esac
done

# Validate inputs
if [ -z "$INPUT_VIDEO" ] || [ -z "$OUTPUT_VIDEO" ]; then
    echo -e "${RED}Error: Input and output video files required${NC}"
    usage
fi

if [ ! -f "$INPUT_VIDEO" ]; then
    echo -e "${RED}Error: Input file not found: $INPUT_VIDEO${NC}"
    exit 1
fi

# Default to all effects if no specific flags
if [ -z "$GLITCH_FLAGS" ]; then
    GLITCH_FLAGS="-a"
fi

# Check dependencies
check_deps

# Create temporary directory
TEMP_DIR=$(mktemp -d -t isp_glitch_XXXXXX)
trap "rm -rf $TEMP_DIR" EXIT

echo -e "${BLUE}╔════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  OMAP3 ISP Glitch Video Processor             ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${GREEN}Input:${NC}       $INPUT_VIDEO"
echo -e "${GREEN}Output:${NC}      $OUTPUT_VIDEO"
echo -e "${GREEN}Intensity:${NC}   $INTENSITY"
echo -e "${GREEN}Effects:${NC}     $GLITCH_FLAGS"
if [ -n "$SEED" ]; then
    echo -e "${GREEN}Seed:${NC}        $SEED"
fi
echo -e "${GREEN}Temp Dir:${NC}    $TEMP_DIR"
echo ""

# Get video info
echo -e "${YELLOW}[1/5] Analyzing video...${NC}"
VIDEO_FPS=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of default=noprint_wrappers=1:nokey=1 "$INPUT_VIDEO" | bc -l | xargs printf "%.2f")
VIDEO_RES=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=s=x:p=0 "$INPUT_VIDEO")
VIDEO_WIDTH=$(echo $VIDEO_RES | cut -d'x' -f1)
VIDEO_HEIGHT=$(echo $VIDEO_RES | cut -d'x' -f2)
TOTAL_FRAMES=$(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=nb_read_frames -of csv=p=0 "$INPUT_VIDEO")

echo "  Resolution: ${VIDEO_RES}"
echo "  FPS: ${VIDEO_FPS}"
echo "  Total frames: ${TOTAL_FRAMES}"

# Build ffmpeg input options
FFMPEG_INPUT_OPTS=""
if [ -n "$START_TIME" ]; then
    FFMPEG_INPUT_OPTS="$FFMPEG_INPUT_OPTS -ss $START_TIME"
fi
if [ -n "$DURATION" ]; then
    FFMPEG_INPUT_OPTS="$FFMPEG_INPUT_OPTS -t $DURATION"
fi

# Scale if requested
SCALE_PARAM=""
if [ -n "$RESOLUTION" ]; then
    SCALE_PARAM="-vf scale=$RESOLUTION"
    VIDEO_RES=$RESOLUTION
    echo "  Scaling to: $RESOLUTION"
fi

# Extract frames
echo ""
echo -e "${YELLOW}[2/5] Extracting frames to PPM...${NC}"
ffmpeg -i "$INPUT_VIDEO" $FFMPEG_INPUT_OPTS $SCALE_PARAM -f image2 -pix_fmt rgb24 "$TEMP_DIR/frame_%06d.ppm" -v error -stats

FRAME_COUNT=$(ls -1 $TEMP_DIR/frame_*.ppm 2>/dev/null | wc -l)
echo "  Extracted: $FRAME_COUNT frames"

if [ $FRAME_COUNT -eq 0 ]; then
    echo -e "${RED}Error: No frames extracted${NC}"
    exit 1
fi

# Process frames
echo ""
echo -e "${YELLOW}[3/5] Applying ISP glitches to each frame...${NC}"
echo "  This may take a while..."

PROCESSED=0
FAILED=0
START_TIME_PROC=$(date +%s)

for frame in $TEMP_DIR/frame_*.ppm; do
    frame_num=$(basename "$frame" .ppm | sed 's/frame_//')
    output_frame="$TEMP_DIR/glitched_${frame_num}.ppm"
    
    # Use seed if specified, otherwise let it vary by frame
    SEED_OPT=""
    if [ -n "$SEED" ]; then
        # Vary seed by frame number for reproducible but different results per frame
        FRAME_SEED=$((SEED + 10#$frame_num))
        SEED_OPT="-s $FRAME_SEED"
    fi
    
    # Process frame
    if ./isp_glitch_simulator -i $INTENSITY $GLITCH_FLAGS $SEED_OPT "$frame" "$output_frame" 2>&1 | grep -q "Done"; then
        PROCESSED=$((PROCESSED + 1))
        # Show progress every 10 frames
        if [ $((PROCESSED % 10)) -eq 0 ]; then
            PERCENT=$((PROCESSED * 100 / FRAME_COUNT))
            echo -ne "  Progress: $PROCESSED/$FRAME_COUNT frames ($PERCENT%)\r"
        fi
    else
        FAILED=$((FAILED + 1))
        echo -e "\n  ${RED}Warning: Failed to process frame $frame_num${NC}"
    fi
    
    # Clean up input frame to save space
    rm -f "$frame"
done
echo ""

END_TIME_PROC=$(date +%s)
PROC_DURATION=$((END_TIME_PROC - START_TIME_PROC))
echo "  Processed: $PROCESSED frames in ${PROC_DURATION}s"
if [ $FAILED -gt 0 ]; then
    echo -e "  ${YELLOW}Failed: $FAILED frames${NC}"
fi

# Reassemble video
echo ""
echo -e "${YELLOW}[4/5] Reassembling video...${NC}"

# Use original FPS unless overridden
OUTPUT_FPS=${FPS:-$VIDEO_FPS}
echo "  FPS: $OUTPUT_FPS"

# Extract audio from original
AUDIO_FILE="$TEMP_DIR/audio.aac"
ffmpeg -i "$INPUT_VIDEO" $FFMPEG_INPUT_OPTS -vn -acodec copy "$AUDIO_FILE" -v error 2>/dev/null
HAS_AUDIO=$?

# Reassemble with high quality settings
if [ $HAS_AUDIO -eq 0 ] && [ -f "$AUDIO_FILE" ]; then
    echo "  Including audio track"
    ffmpeg -framerate $OUTPUT_FPS -i "$TEMP_DIR/glitched_%06d.ppm" -i "$AUDIO_FILE" \
        -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
        -c:a aac -b:a 192k \
        -y "$OUTPUT_VIDEO" -v error -stats
else
    echo "  No audio track"
    ffmpeg -framerate $OUTPUT_FPS -i "$TEMP_DIR/glitched_%06d.ppm" \
        -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
        -y "$OUTPUT_VIDEO" -v error -stats
fi

# Optionally keep frames
if [ $KEEP_FRAMES -eq 1 ]; then
    FRAMES_DIR="frames_$(basename ${OUTPUT_VIDEO%.*})"
    mkdir -p "$FRAMES_DIR"
    mv "$TEMP_DIR"/glitched_*.ppm "$FRAMES_DIR/"
    echo "  Kept frames in: $FRAMES_DIR/"
fi

# Results
echo ""
echo -e "${YELLOW}[5/5] Complete!${NC}"
echo ""

if [ -f "$OUTPUT_VIDEO" ]; then
    OUTPUT_SIZE=$(du -h "$OUTPUT_VIDEO" | cut -f1)
    echo -e "${GREEN}✓ Success!${NC}"
    echo ""
    echo "  Output: $OUTPUT_VIDEO"
    echo "  Size: $OUTPUT_SIZE"
    echo ""
    echo "View the glitched video:"
    echo "  \$BROWSER \"$OUTPUT_VIDEO\""
else
    echo -e "${RED}✗ Error: Output video not created${NC}"
    exit 1
fi

echo ""
echo -e "${BLUE}═══════════════════════════════════════════════${NC}"
