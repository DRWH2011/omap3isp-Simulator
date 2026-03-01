#!/usr/bin/env python3
"""
Real-time OMAP3 ISP Hardware Glitch Simulator
Processes video/webcam streams with authentic ISP failures in real-time
"""

import cv2
import numpy as np
import argparse
import os
from threading import Thread
import time

# lightweight web UI dependencies (optional)
try:
    from flask import Flask, Response, request, render_template_string
    _HAS_FLASK = True
except ImportError:
    _HAS_FLASK = False

# global references used by web server
_web_processor = None
_web_frame = None
_app = None

class ISPGlitchProcessor:
    """Real-time ISP hardware glitch processor

    The processor exposes both a monolithic ``process_frame`` method that runs
    every enabled effect and a registry of individual effect callables.  You can
    therefore treat each effect as an independent "handle" if desired.

    Example usage::

        proc = ISPGlitchProcessor()
        frame = cv2.imread('input.png')

        # apply only the dead-pixel effect
        result = proc.apply_effect('dead_pixels', frame.copy())

        # run a sequence of effects manually
        for name in ['hot_pixels','line_buffer']:
            result = proc.apply_effect(name, result)

        # list available effects
        print(proc.available_effects())

        # the normal video loop simply does
        out = proc.process_frame(frame)
    """
    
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
        
        # build effect registry after attributes exist
        self._build_registry()

    def _build_registry(self):
        """Create a name->callable mapping for each effect.

        Each callable takes a frame (np.ndarray) and returns the modified frame.  The
        default ``process_frame`` uses this registry to run all enabled effects in
        order, but you can also call an effect directly by name.
        """
        self._effects = [
            ('dead_pixels', self.dead_pixels),
            ('hot_pixels', self.hot_pixels),
            ('line_buffer', self.line_buffer_overflow),
            ('sync_error', self.sync_error),
            ('cfa_interpolation', self.cfa_interpolation),
            ('bayer_pattern', self.bayer_pattern),
            ('lens_shading', self.lens_shading),
            ('white_balance', self.white_balance_failure),
            ('color_matrix', self.color_matrix_corruption),
            ('gamma', self.gamma_failure),
            ('auto_exposure', self.auto_exposure_failure),
            ('dma', self.dma_corruption),
            ('black_level', self.black_level_error),
            ('scaling', self.scaling_artifacts),
        ]
        # allows lookup by name
        self.effects = {name: func for name, func in self._effects}

    def available_effects(self):
        """Return a list of registered effect names."""
        return list(self.effects.keys())

    def apply_effect(self, name, frame):
        """Apply a single named effect to ``frame`` and return the result.

        The caller is responsible for copying the frame if they don't want in-place
        modification.  ``name`` must be one of ``available_effects()``.
        """
        if name not in self.effects:
            raise KeyError(f"Unknown effect '{name}'")
        return self.effects[name](frame)
    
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
        """Run every enabled effect in sequence and return the modified frame.

        Internally this simply iterates the ``self._effects`` registry; the
        individual effect methods already check their respective ``enable_*``
        flags.
        """
        for name, func in self._effects:
            frame = func(frame)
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


def _start_web_app(processor, port=5000):
    global _web_processor, _web_frame, _app
    if not _HAS_FLASK:
        raise RuntimeError('Flask is required for web UI (pip install flask)')

    _web_processor = processor
    _app = Flask(__name__)

    # build a list of effect checkboxes from processor.available_effects()
    effect_names = processor.available_effects()
    checkbox_html = ''
    effect_scripts = ''
    for name in effect_names:
        checkbox_html += f"<div><label><input type=\"checkbox\" id=\"ef_{name}\" checked> {name.replace('_',' ').title()}</label></div>\n"
        effect_scripts += f"document.getElementById('ef_{name}').onchange = e=> setParam('{name}', e.target.checked);\n"

    index_html = f'''
<!DOCTYPE html>
<html><head><title>ISP Glitch Controls</title>
<style>
  body {{ margin:0; overflow:hidden; font-family: sans-serif; }}
  #container {{ display:flex; height:100vh; }}
  #video {{ flex:1; object-fit:contain; width:100%; height:100%; }}
  #controls {{ width:220px; padding:10px; background:#222; color:#eee; overflow:auto; }}
  #controls h3 {{ margin-top:0; }}
  #controls input[type=range] {{ width:100%; }}
  #controls label {{ display:block; margin:4px 0; }}
</style>
</head><body>
<div id="container">
  <div id="vidwrap"><img id="video" src="/video_feed" /></div>
  <div id="controls">
    <h3>Parameters</h3>
    Intensity: <input type="range" id="intensity" min="0" max="100" value="{int(processor.intensity*100)}"><br>
    <h3>Effects</h3>
    {checkbox_html}
    <div style="margin-top:1em; font-size:0.9em;">
      <em>Origin ISP: OMAP3 CCDC/ISP (Gear360 camera)</em>
    </div>
  </div>
</div>
<script>
const setParam = (key,val)=>fetch(`/set?${key}=${val}`);
const ctrl = document.getElementById('intensity');
ctrl.oninput = () => setParam('intensity', ctrl.value/100);

// effect checkboxes
{effect_scripts}

// allow clicking video to toggle fullscreen
const vid = document.getElementById('video');
vid.onclick = ()=>{
  if (document.fullscreenElement) document.exitFullscreen();
  else vid.requestFullscreen();
};
</script>
</body></html>'''

    @_app.route('/')
    def index():
        return render_template_string(index_html)

    @_app.route('/video_feed')
    def video_feed():
        def gen():
            global _web_frame
            while True:
                if _web_frame is not None:
                    ret, jpeg = cv2.imencode('.jpg', _web_frame)
                    frame_bytes = jpeg.tobytes()
                    yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                time.sleep(0.03)
        return Response(gen(), mimetype='multipart/x-mixed-replace; boundary=frame')

    @_app.route('/set')
    def set_param():
        # handle simple params
        for key in request.args:
            val = request.args.get(key)
            if hasattr(_web_processor, key):
                attr = getattr(_web_processor, key)
                if isinstance(attr, bool):
                    setattr(_web_processor, key, val in ('1','true','True'))
                else:
                    try:
                        setattr(_web_processor, key, float(val))
                    except ValueError:
                        pass
        return ('', 204)

    thread = Thread(target=_app.run, kwargs={'host': '0.0.0.0', 'port': port, 'debug': False, 'use_reloader': False})
    thread.daemon = True
    thread.start()


def main():
    parser = argparse.ArgumentParser(description='Real-time OMAP3 ISP Hardware Glitch Simulator')
    parser.add_argument('-i', '--input', default='0', help='Input video file or camera index (default: 0)')
    parser.add_argument('-o', '--output', help='Output video file (optional)')
    parser.add_argument('--intensity', type=float, default=0.5, help='Initial intensity (0.0-1.0)')
    parser.add_argument('--fps', type=int, default=30, help='Target FPS')
    parser.add_argument('--web', action='store_true', help='Serve a simple web UI instead of OpenCV windows')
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
    
    # Create control window (unless we're using web UI or there's no display)
    if not args.web and ('DISPLAY' in os.environ and os.environ['DISPLAY']):
        create_control_window(processor)
    elif args.web:
        print('Controls will be available via web interface')
    
    # Output writer
    out = None
    if args.output:
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(args.output, fourcc, fps, (width, height))
    
    # FPS tracking
    frame_count = 0
    start_time = time.time()
    
    # if we are running in web/headless mode start the server
    if args.web:
        _start_web_app(processor)
        print('Web UI listening on port 5000 - use VS Code port forwarding or open in browser')
    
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
            
            # expose frame for web server if running
            if args.web:
                global _web_frame
                _web_frame = glitched_frame.copy()
            else:
                cv2.imshow('Original', frame)
                cv2.imshow('ISP Glitched', glitched_frame)
            
            # Write output
            if out:
                out.write(glitched_frame)
            
            # Handle keys only if not web/headless
            if not args.web:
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
