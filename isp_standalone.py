#!/usr/bin/env python3
"""
OMAP3 ISP Glitch Simulator - Standalone Desktop Version
Real-time video processing with OpenCV GUI
No web dependencies, native performance
"""

import cv2
import numpy as np
import argparse
import sys
from pathlib import Path
from tkinter import filedialog, Tk

# Import the RealisticISP class from the web version
import importlib.util
spec = importlib.util.spec_from_file_location("isp_module", "isp_realistic_pipeline.py")
isp_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(isp_module)
RealisticISP = isp_module.RealisticISP


class StandaloneISP:
    def __init__(self, video_path=None):
        self.video_path = video_path
        self.cap = None
        self.processor = RealisticISP()
        self.paused = False
        self.fps = 30
        self.frame_count = 0
        self.total_frames = 0
        
        # Create windows
        cv2.namedWindow('OMAP3 ISP Simulator', cv2.WINDOW_NORMAL)
        cv2.resizeWindow('OMAP3 ISP Simulator', 1280, 720)
        cv2.namedWindow('Controls', cv2.WINDOW_NORMAL)
        cv2.resizeWindow('Controls', 400, 800)
        
        # Create trackbars for master parameters
        self._create_master_trackbars()
        
        # Create trackbars for individual effects
        self._create_effect_trackbars()
        
        # Load video if provided, otherwise show file picker
        if video_path:
            self.load_video(video_path)
        else:
            self.show_file_picker()
    
    def _create_master_trackbars(self):
        """Create trackbars for the 5 master parameters"""
        cv2.createTrackbar('ISO Gain', 'Controls', 400, 6400, self._update_iso)
        cv2.createTrackbar('Sensor Temp', 'Controls', 35, 85, self._update_temp)
        cv2.createTrackbar('Process Load', 'Controls', 30, 100, self._update_load)
        cv2.createTrackbar('Power (x10)', 'Controls', 10, 10, self._update_power)
        cv2.createTrackbar('Sensor Health', 'Controls', 100, 100, self._update_health)
        
        # Auto-system toggles (0 or 1)
        cv2.createTrackbar('Auto-Exposure', 'Controls', 1, 1, self._toggle_ae)
        cv2.createTrackbar('Auto-WB', 'Controls', 1, 1, self._toggle_awb)
        cv2.createTrackbar('Thermal Drift', 'Controls', 1, 1, self._toggle_thermal)
        cv2.createTrackbar('All Auto', 'Controls', 1, 1, self._toggle_all_auto)
    
    def _create_effect_trackbars(self):
        """Create trackbars for key individual effects (0-100 scale)"""
        effects = [
            'Readout Noise', 'Shot Noise', 'Dark Current',
            'False Color', 'Zipper', 'Color Fringe',
            'Sharpen', 'Halo', 'Ringing',
            'Chroma NR', 'Spatial NR',
            'Purple Fringe', 'Bloom', 'Smear',
            'Lens Aberr', 'Vignette',
            'Crush Blacks', 'Blow Highs', 'Posterize',
            'Saturation', 'Hue Shift',
            'Dead Pixels', 'Hot Pixels', 'Dead Rows',
            'Banding', 'Fixed Pattern'
        ]
        
        for effect in effects:
            # Start at 30 for most effects
            cv2.createTrackbar(effect, 'Controls', 30, 100, self._update_effect)
    
    def _update_iso(self, val):
        self.processor.iso_gain = max(100, val)
    
    def _update_temp(self, val):
        self.processor.sensor_temp = val
    
    def _update_load(self, val):
        self.processor.processing_load = val / 100.0
    
    def _update_power(self, val):
        self.processor.power_voltage = val / 10.0
    
    def _update_health(self, val):
        self.processor.sensor_health = val / 100.0
    
    def _toggle_ae(self, val):
        self.processor.auto_exposure_enable = bool(val)
    
    def _toggle_awb(self, val):
        self.processor.auto_wb_enable = bool(val)
    
    def _toggle_thermal(self, val):
        self.processor.thermal_drift_enable = bool(val)
    
    def _toggle_all_auto(self, val):
        self.processor.enable_auto_systems = bool(val)
    
    def _update_effect(self, val):
        """Update individual effect intensities based on trackbar changes"""
        # Get all trackbar values and update processor
        mapping = {
            'Readout Noise': 'int_readout_noise',
            'Shot Noise': 'int_shot_noise',
            'Dark Current': 'int_dark_current',
            'False Color': 'int_false_color',
            'Zipper': 'int_zipper',
            'Color Fringe': 'int_color_fringe',
            'Sharpen': 'int_sharpen',
            'Halo': 'int_halo',
            'Ringing': 'int_ringing',
            'Chroma NR': 'int_chroma_nr',
            'Spatial NR': 'int_spatial_nr',
            'Purple Fringe': 'int_purple_fringe',
            'Bloom': 'int_bloom',
            'Smear': 'int_smear',
            'Lens Aberr': 'int_lens_aberration',
            'Vignette': 'int_vignette',
            'Crush Blacks': 'int_crush_blacks',
            'Blow Highs': 'int_blow_highlights',
            'Posterize': 'int_posterize',
            'Saturation': 'int_saturation',
            'Hue Shift': 'int_hue_shift',
            'Dead Pixels': 'int_dead_pixels',
            'Hot Pixels': 'int_hot_pixels',
            'Dead Rows': 'int_dead_rows',
            'Banding': 'int_banding',
            'Fixed Pattern': 'int_fixed_pattern'
        }
        
        for trackbar_name, attr_name in mapping.items():
            val = cv2.getTrackbarPos(trackbar_name, 'Controls')
            setattr(self.processor, attr_name, val / 100.0)
    
    def show_file_picker(self):
        """Show file picker dialog to select video"""
        root = Tk()
        root.withdraw()  # Hide the root window
        root.attributes('-topmost', True)  # Bring to front
        
        file_path = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[
                ("Video Files", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv"),
                ("MP4", "*.mp4"),
                ("AVI", "*.avi"),
                ("MOV", "*.mov"),
                ("All Files", "*.*")
            ]
        )
        
        root.destroy()
        
        if file_path:
            self.load_video(file_path)

    
    def load_video(self, path):
        """Load a video file"""
        if self.cap is not None:
            self.cap.release()
        
        self.cap = cv2.VideoCapture(str(path))
        if not self.cap.isOpened():
            print(f"Error: Could not open video: {path}")
            return False
        
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.frame_count = 0
        self.video_path = path
        
        print(f"Loaded: {path}")
        print(f"FPS: {self.fps:.2f}, Frames: {self.total_frames}")
        return True
    
    def process_frame(self, frame):
        """Process a single frame through the ISP pipeline"""
        self.processor._compute_derived_values()
        self.processor._auto_exposure(frame)
        self.processor._auto_white_balance(frame)
        self.processor._thermal_drift()
        
        return self.processor.process_frame(frame)
    
    def run(self):
        """Main processing loop"""
        if self.cap is None:
            print("No video loaded. Press 'o' to open a video file.")
            # Show blank frame
            blank = np.zeros((720, 1280, 3), dtype=np.uint8)
            cv2.putText(blank, "No video loaded - Press 'o' to browse", (350, 360),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (100, 100, 100), 2)
            cv2.imshow('OMAP3 ISP Simulator', blank)
        
        frame_delay = int(1000 / self.fps) if self.fps > 0 else 33
        
        print("\nControls:")
        print("  SPACE - Pause/Resume")
        print("  o - Open video file (file browser)")
        print("  r - Restart video")
        print("  q/ESC - Quit")
        print("  Arrow Keys - Seek (left/right: 1s, up/down: 10s)")
        
        while True:
            if not self.paused and self.cap is not None and self.cap.isOpened():
                ret, frame = self.cap.read()
                
                if not ret:
                    # Loop video
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    self.frame_count = 0
                    continue
                
                # Process frame
                processed = self.process_frame(frame)
                
                # Add overlay info
                self.frame_count += 1
                info = f"Frame {self.frame_count}/{self.total_frames} | ISO {int(self.processor.iso_gain)} | Temp {self.processor.sensor_temp:.1f}C"
                cv2.putText(processed, info, (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                if self.processor.enable_auto_systems:
                    cv2.putText(processed, "AUTO", (processed.shape[1] - 80, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                
                cv2.imshow('OMAP3 ISP Simulator', processed)
            
            # Handle keyboard input
            key = cv2.waitKey(frame_delay if not self.paused else 100) & 0xFF
            
            if key == ord('q') or key == 27:  # q or ESC
                break
            elif key == ord(' '):  # SPACE
                self.paused = not self.paused
                print("Paused" if self.paused else "Resumed")
            elif key == ord('o'):  # Open file
                self.show_file_picker()
            elif key == ord('r'):  # Restart
                if self.cap is not None:
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    self.frame_count = 0
                    print("Restarted video")
            elif key == 81 or key == 2:  # Left arrow
                if self.cap is not None:
                    new_pos = max(0, self.frame_count - int(self.fps))
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
                    self.frame_count = new_pos
            elif key == 83 or key == 3:  # Right arrow
                if self.cap is not None:
                    new_pos = min(self.total_frames - 1, self.frame_count + int(self.fps))
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
                    self.frame_count = new_pos
            elif key == 82 or key == 0:  # Up arrow
                if self.cap is not None:
                    new_pos = max(0, self.frame_count - int(self.fps * 10))
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
                    self.frame_count = new_pos
            elif key == 84 or key == 1:  # Down arrow
                if self.cap is not None:
                    new_pos = min(self.total_frames - 1, self.frame_count + int(self.fps * 10))
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
                    self.frame_count = new_pos
        
        # Cleanup
        if self.cap is not None:
            self.cap.release()
        cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description='OMAP3 ISP Glitch Simulator - Standalone')
    parser.add_argument('-i', '--input', type=str, help='Input video file')
    args = parser.parse_args()
    
    app = StandaloneISP(video_path=args.input)
    app.run()


if __name__ == '__main__':
    main()
