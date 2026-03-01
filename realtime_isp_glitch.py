#!/usr/bin/env python3
"""
Real-time OMAP3 ISP Hardware Glitch Simulator
Processes video/webcam streams with authentic ISP failures in real-time
"""

import cv2
import numpy as np
import argparse
from threading import Thread
import time

class ISPGlitchProcessor:
    """Real-time ISP hardware glitch processor"""
    
    def __init__(self):
        self.intensity = 0.5
        
       # ISP Hardware glitch enables
        self.enable_dead_pixels = True
        self.enable_hot_pixels = True
        self.enable_line_buffer = True
        self.enable_sync_error = False
        self.enable_cfa = True
        self.enable_bayer = False
        self.enable_lens_shading = True
        self.enable_white_balance = True
        self.enable_color_matrix = True
        self.enable_gamma = False
        self.enable_auto_exposure = True
        self.enable_dma = True
        self.enable_black_level = True
        self.enable_scaling = True
        
        self.seed = int(time.time())
        np.random.seed(self.seed)
    
    def dead_pixels(self, frame):
        """CCDC: Dead pixels"""
        if not self.enable_dead_pixels: return frame
        h, w = frame.shape[:2]
        num_dead = int(h * w * self.intensity * 0.001)
        
        for _ in range(num_dead):
            x, y = np.random.randint(0, w), np.random.randint(0, h)
            frame[y, x] = 0
        return frame
    
    def hot_pixels(self, frame):
        """CCDC: Hot pixels"""
        if not self.enable_hot_pixels: return frame
        h, w = frame.shape[:2]
        num_hot = int(h * w * self.intensity * 0.001)
        
        for _ in range(num_hot):
            x, y = np.random.randint(0, w), np.random.randint(0, h)
            frame[y, x] = 255
        return frame
    
    def line_buffer_overflow(self, frame):
        """CCDC: Line buffer overflow"""
        if not self.enable_line_buffer: return frame
        h = frame.shape[0]
        num_lines = int(h * self.intensity * 0.05)
        
        for _ in range(num_lines):
            y = np.random.randint(0, h)
            corruption_type = np.random.randint(0, 3)
            
            if corruption_type == 0 and y > 0:
                frame[y] = frame[y - 1]  # Repeat previous line
            elif corruption_type == 1:
                frame[y] = 0  # Zero line
            else:
                frame[y] = np.random.randint(0, 256, frame[y].shape, dtype=np.uint8)  # Noise
        
        return frame
    
    def sync_error(self, frame):
        """CCDC: Frame sync error"""
        if not self.enable_sync_error: return frame
        if np.random.random() > self.intensity * 0.3: return frame
        
        h, w = frame.shape[:2]
        shift_line = h // 2 + np.random.randint(-h // 4, h // 4)
        shift_amount = np.random.randint(0, int(w * 0.1))
        
        frame[shift_line:] = np.roll(frame[shift_line:], shift_amount, axis=1)
        return frame
    
    def cfa_interpolation(self, frame):
        """CFA: Demosaicing errors"""
        if not self.enable_cfa: return frame
        h, w = frame.shape[:2]
        num_regions = int(h * w * self.intensity * 0.0001)
        
        for _ in range(num_regions):
            cx, cy = np.random.randint(20, w-20), np.random.randint(20, h-20)
            radius = np.random.randint(5, 20)
            
            y1, y2 = max(0, cy-radius), min(h, cy+radius)
            x1, x2 = max(0, cx-radius), min(w, cx+radius)
            
            region = frame[y1:y2, x1:x2].astype(np.int16)
            coef = np.random.randint(-50, 50)
            
            region[:, :, 0] = np.clip(region[:, :, 0] + coef, 0, 255)
            region[:, :, 1] = np.clip(region[:, :, 1] - coef // 2, 0, 255)
            region[:, :, 2] = np.clip(region[:, :, 2] + coef, 0, 255)
            
            frame[y1:y2, x1:x2] = region.astype(np.uint8)
        
        return frame
    
    def bayer_pattern(self, frame):
        """CFA: Visible Bayer pattern"""
        if not self.enable_bayer: return frame
        h, w = frame.shape[:2]
        
        # Apply RGGB Bayer pattern suppression
        mask = np.random.random((h // 2, w // 2)) < self.intensity * 0.3
        mask = np.repeat(np.repeat(mask, 2, axis=0), 2, axis=1)
        mask = mask[:h, :w]
        
        frame[::2, ::2, 1][mask[::2, ::2]] //= 2  # R pixel
        frame[::2, ::2, 2][mask[::2, ::2]] //= 2
        frame[1::2, 1::2, 0][mask[1::2, 1::2]] //= 2  # B pixel
        frame[1::2, 1::2, 1][mask[1::2, 1::2]] //= 2
        
        return frame
    
    def lens_shading(self, frame):
        """LSC: Lens shading correction failure (vignetting)"""
        if not self.enable_lens_shading: return frame
        h, w = frame.shape[:2]
        
        y, x = np.ogrid[:h, :w]
        cx, cy = w / 2, h / 2
        dist = np.sqrt((x - cx)**2 + (y - cy)**2)
        max_dist = np.sqrt(cx**2 + cy**2)
        
        falloff = 1.0 - (dist / max_dist) * self.intensity
        falloff = falloff[:, :, np.newaxis]
        
        frame = (frame * falloff).astype(np.uint8)
        return frame
    
    def white_balance_failure(self, frame):
        """Preview: White balance failure"""
        if not self.enable_white_balance: return frame
        
        r_gain = 1.0 + (np.random.random() - 0.5) * self.intensity
        g_gain = 1.0 + (np.random.random() - 0.5) * self.intensity * 0.5
        b_gain = 1.0 + (np.random.random() - 0.5) * self.intensity
        
        frame = frame.astype(np.float32)
        frame[:, :, 0] = np.clip(frame[:, :, 0] * b_gain, 0, 255)
        frame[:, :, 1] = np.clip(frame[:, :, 1] * g_gain, 0, 255)
        frame[:, :, 2] = np.clip(frame[:, :, 2] * r_gain, 0, 255)
        
        return frame.astype(np.uint8)
    
    def color_matrix_corruption(self, frame):
        """Preview: Color matrix corruption"""
        if not self.enable_color_matrix: return frame
        
        mask = np.random.random(frame.shape[:2]) < self.intensity * 0.1
        
        corrupted = frame.copy().astype(np.float32)
        corrupted[:, :, 0] = corrupted[:, :, 0] * 0.7 + corrupted[:, :, 1] * 0.3
        corrupted[:, :, 1] = corrupted[:, :, 1] * 0.6 + corrupted[:, :, 2] * 0.4
        corrupted[:, :, 2] = corrupted[:, :, 2] * 0.7 + frame[:, :, 0] * 0.3
        
        frame[mask] = corrupted[mask].astype(np.uint8)
        return frame
    
    def gamma_failure(self, frame):
        """Preview: Gamma failure"""
        if not self.enable_gamma: return frame
        if np.random.random() > self.intensity: return frame
        
        # Invert gamma
        frame = 255 - cv2.LUT(255 - frame, np.arange(256, dtype=np.uint8))
        return frame
    
    def auto_exposure_failure(self, frame):
        """H3A: Auto-exposure failure"""
        if not self.enable_auto_exposure: return frame
        
        exposure = (1.0 + self.intensity) if np.random.random() < 0.5 else (1.0 - self.intensity * 0.8)
        frame = np.clip(frame.astype(np.float32) * exposure, 0, 255).astype(np.uint8)
        return frame
    
    def dma_corruption(self, frame):
        """DMA: Transfer corruption (blocky artifacts)"""
        if not self.enable_dma: return frame
        h, w = frame.shape[:2]
        num_blocks = int(h * w * self.intensity * 0.00001)
        
        for _ in range(num_blocks):
            bx = np.random.randint(0, w - 32)
            by = np.random.randint(0, h - 32)
            bw = np.random.randint(8, 32)
            bh = np.random.randint(8, 32)
            
            color = np.random.randint(0, 256, 3, dtype=np.uint8)
            frame[by:by+bh, bx:bx+bw] = color
        
        return frame
    
    def black_level_error(self, frame):
        """Preview: Black level clamping error"""
        if not self.enable_black_level: return frame
        
        offset = int((np.random.random() - 0.5) * self.intensity * 100)
        frame = np.clip(frame.astype(np.int16) + offset, 0, 255).astype(np.uint8)
        return frame
    
    def scaling_artifacts(self, frame):
        """Resizer: Scaling artifacts"""
        if not self.enable_scaling: return frame
        
        block_size = 2 + int(self.intensity * 8)
        h, w = frame.shape[:2]
        
        for y in range(0, h, block_size):
            for x in range(0, w, block_size):
                if np.random.random() < self.intensity * 0.2:
                    y2 = min(y + block_size, h)
                    x2 = min(x + block_size, w)
                    frame[y:y2, x:x2] = frame[y, x]
        
        return frame
    
    def process_frame(self, frame):
        """Process single frame with all enabled ISP glitches"""
        # CCDC failures
        frame = self.dead_pixels(frame)
        frame = self.hot_pixels(frame)
        frame = self.line_buffer_overflow(frame)
        frame = self.sync_error(frame)
        
        # CFA failures
        frame = self.cfa_interpolation(frame)
        frame = self.bayer_pattern(frame)
        
        # LSC failures
        frame = self.lens_shading(frame)
        
        # Preview engine failures
        frame = self.white_balance_failure(frame)
        frame = self.color_matrix_corruption(frame)
        frame = self.gamma_failure(frame)
        
        # H3A failures
        frame = self.auto_exposure_failure(frame)
        
        # DMA/Memory failures
        frame = self.dma_corruption(frame)
        frame = self.black_level_error(frame)
        
        # Resizer failures
        frame = self.scaling_artifacts(frame)
        
        return frame


def create_control_window(processor):
    """Create OpenCV trackbar controls"""
    cv2.namedWindow('ISP Controls')
    
    cv2.createTrackbar('Intensity', 'ISP Controls', 50, 100, 
                       lambda v: setattr(processor, 'intensity', v / 100.0))
    
    cv2.createTrackbar('Dead Pixels', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_dead_pixels', bool(v)))
    cv2.createTrackbar('Hot Pixels', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_hot_pixels', bool(v)))
    cv2.createTrackbar('Line Buffer', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_line_buffer', bool(v)))
    cv2.createTrackbar('Sync Error', 'ISP Controls', 0, 1,
                       lambda v: setattr(processor, 'enable_sync_error', bool(v)))
    cv2.createTrackbar('CFA Interp', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_cfa', bool(v)))
    cv2.createTrackbar('Bayer Pattern', 'ISP Controls', 0, 1,
                       lambda v: setattr(processor, 'enable_bayer', bool(v)))
    cv2.createTrackbar('Lens Shading', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_lens_shading', bool(v)))
    cv2.createTrackbar('White Balance', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_white_balance', bool(v)))
    cv2.createTrackbar('Color Matrix', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_color_matrix', bool(v)))
    cv2.createTrackbar('Gamma', 'ISP Controls', 0, 1,
                       lambda v: setattr(processor, 'enable_gamma', bool(v)))
    cv2.createTrackbar('Auto Exposure', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_auto_exposure', bool(v)))
    cv2.createTrackbar('DMA Corrupt', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_dma', bool(v)))
    cv2.createTrackbar('Black Level', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_black_level', bool(v)))
    cv2.createTrackbar('Scaling', 'ISP Controls', 1, 1,
                       lambda v: setattr(processor, 'enable_scaling', bool(v)))


def main():
    parser = argparse.ArgumentParser(description='Real-time OMAP3 ISP Hardware Glitch Simulator')
    parser.add_argument('-i', '--input', default='0', help='Input video file or camera index (default: 0)')
    parser.add_argument('-o', '--output', help='Output video file (optional)')
    parser.add_argument('--intensity', type=float, default=0.5, help='Initial intensity (0.0-1.0)')
    parser.add_argument('--fps', type=int, default=30, help='Target FPS')
    args = parser.parse_args()
    
    # Open video source
    if args.input.isdigit():
        cap = cv2.VideoCapture(int(args.input))
    else:
        cap = cv2.VideoCapture(args.input)
    
    if not cap.isOpened():
        print(f"Error: Cannot open video source: {args.input}")
        return
    
    # Get video properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = args.fps
    
    print("=" * 60)
    print("  OMAP3 ISP Real-Time Hardware Glitch Simulator")
    print("=" * 60)
    print(f"  Input: {args.input}")
    print(f"  Resolution: {width}x{height}")
    print(f"  Target FPS: {fps}")
    print()
    print("  Controls:")
    print("    - Use trackbars to enable/disable effects")
    print("    - Press 'q' to quit")
    print("    - Press 's' to save screenshot")
    print("=" * 60)
    print()
    
    # Initialize processor
    processor = ISPGlitchProcessor()
    processor.intensity = args.intensity
    
    # Create control window
    create_control_window(processor)
    
    # Output writer
    out = None
    if args.output:
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(args.output, fourcc, fps, (width, height))
    
    # FPS tracking
    frame_count = 0
    start_time = time.time()
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                if args.input.isdigit():  # Camera
                    continue
                else:  # Video file ended
                    break
            
            # Process frame
            glitched_frame = processor.process_frame(frame.copy())
            
            # Calculate FPS
            frame_count += 1
            elapsed = time.time() - start_time
            current_fps = frame_count / elapsed if elapsed > 0 else 0
            
            # Add overlay
            cv2.putText(glitched_frame, f'FPS: {current_fps:.1f}', (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(glitched_frame, f'Intensity: {processor.intensity:.2f}', (10, 70),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Display
            cv2.imshow('Original', frame)
            cv2.imshow('ISP Glitched', glitched_frame)
            
            # Write output
            if out:
                out.write(glitched_frame)
            
            # Handle keys
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                filename = f'screenshot_{int(time.time())}.png'
                cv2.imwrite(filename, glitched_frame)
                print(f"Saved: {filename}")
            
    except KeyboardInterrupt:
        print("\nStopping...")
    
    finally:
        cap.release()
        if out:
            out.release()
        cv2.destroyAllWindows()
        
        print(f"\nProcessed {frame_count} frames")
        print(f"Average FPS: {frame_count / (time.time() - start_time):.2f}")


if __name__ == '__main__':
    main()
