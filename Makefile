# Makefile for OMAP3 ISP Glitch Simulator

CC = gcc
CFLAGS = -Wall -O2 -std=c99
LDFLAGS = -lm

TARGET = isp_glitch_simulator
TARGET_HW = isp_hardware_glitch
SOURCE = isp_glitch_simulator.c
SOURCE_HW = isp_hardware_glitch.c

all: $(TARGET) $(TARGET_HW)

$(TARGET): $(SOURCE)
	$(CC) $(CFLAGS) -o $(TARGET) $(SOURCE) $(LDFLAGS)

$(TARGET_HW): $(SOURCE_HW)
	$(CC) $(CFLAGS) -o $(TARGET_HW) $(SOURCE_HW) $(LDFLAGS)

clean:
	rm -f $(TARGET) $(TARGET_HW)

test: $(TARGET)
	@echo "Creating test image..."
	@convert -size 3840x1920 gradient:blue-red test_input.ppm || \
		(echo "ImageMagick not found. Please install: apt-get install imagemagick" && exit 1)
	@echo "Running glitch simulator..."
	./$(TARGET) -i 0.6 -a test_input.ppm test_output.ppm
	@echo "Converting to viewable format..."
	@convert test_output.ppm test_output.jpg
	@echo "Test complete! View test_output.jpg"

.PHONY: all clean test
