#!/usr/bin/env python3
"""
Interactive Web UI for OMAP3 ISP Glitch Simulator
Provides sliders and real-time controls for glitch effects
"""

from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
import subprocess
import os
import json
import tempfile
import shutil
from pathlib import Path

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max

UPLOAD_FOLDER = Path('uploads')
OUTPUT_FOLDER = Path('outputs')
UPLOAD_FOLDER.mkdir(exist_ok=True)
OUTPUT_FOLDER.mkdir(exist_ok=True)

# Default settings
DEFAULT_SETTINGS = {
    'intensity': 0.6,
    'chromatic': True,
    'noise': True,
    'latitude': True,
    'poles': True,
    'wrap': True,
    'seed': 42
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/settings', methods=['GET'])
def get_settings():
    """Get current default settings"""
    return jsonify(DEFAULT_SETTINGS)

@app.route('/api/process', methods=['POST'])
def process_media():
    """Process image or video with glitch effects"""
    try:
        data = request.json
        input_file = data.get('input_file', 'assets/05_cycling_jpKn9fRfGIU.mp4')
        
        # Parse settings
        intensity = float(data.get('intensity', 0.6))
        chromatic = data.get('chromatic', True)
        noise = data.get('noise', True)
        latitude = data.get('latitude', True)
        poles = data.get('poles', True)
        wrap = data.get('wrap', True)
        seed = int(data.get('seed', 42))
        
        # Video-specific options
        start_time = data.get('start_time', 2)
        duration = data.get('duration', 5)
        resolution = data.get('resolution', '1280x640')
        
        is_video = input_file.lower().endswith(('.mp4', '.mov', '.avi', '.mkv'))
        
        # Build command
        if is_video:
            output_file = OUTPUT_FOLDER / f'glitched_{Path(input_file).stem}.mp4'
            cmd = [
                './glitch_video.sh',
                '-i', str(intensity),
                '-t', str(start_time),
                '-d', str(duration),
                '-r', resolution,
                '-s', str(seed)
            ]
        else:
            # For images, convert first
            temp_ppm = tempfile.mktemp(suffix='.ppm')
            output_ppm = tempfile.mktemp(suffix='.ppm')
            output_file = OUTPUT_FOLDER / f'glitched_{Path(input_file).stem}.jpg'
            
            # Convert to PPM
            subprocess.run(['convert', input_file, temp_ppm], check=True)
            
            cmd = [
                './isp_glitch_simulator',
                '-i', str(intensity),
                '-s', str(seed)
            ]
            
            input_file = temp_ppm
        
        # Add effect flags
        if chromatic:
            cmd.append('-c')
        if noise:
            cmd.append('-n')
        if latitude:
            cmd.append('-l')
        if poles:
            cmd.append('-p')
        if wrap:
            cmd.append('-w')
        
        # Add input and output
        cmd.extend([input_file, str(output_file)])
        
        # Execute
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            # Convert PPM to JPG if image
            if not is_video and output_file.suffix == '.jpg':
                subprocess.run(['convert', output_ppm, str(output_file)], check=True)
                os.unlink(temp_ppm)
                os.unlink(output_ppm)
            
            return jsonify({
                'success': True,
                'output_file': str(output_file.name),
                'message': 'Processing complete!'
            })
        else:
            return jsonify({
                'success': False,
                'error': result.stderr
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/preview', methods=['POST'])
def preview_frame():
    """Generate a quick preview of a single frame"""
    try:
        data = request.json
        input_file = data.get('input_file', 'assets/05_cycling_jpKn9fRfGIU.mp4')
        timestamp = data.get('timestamp', 2.0)
        
        intensity = float(data.get('intensity', 0.6))
        chromatic = data.get('chromatic', True)
        noise = data.get('noise', True)
        latitude = data.get('latitude', True)
        poles = data.get('poles', True)
        wrap = data.get('wrap', True)
        seed = int(data.get('seed', 42))
        
        # Extract single frame
        temp_frame = tempfile.mktemp(suffix='.ppm')
        subprocess.run([
            'ffmpeg', '-ss', str(timestamp), '-i', input_file,
            '-vframes', '1', '-f', 'image2', temp_frame,
            '-v', 'error'
        ], check=True)
        
        # Process frame
        output_frame = tempfile.mktemp(suffix='.ppm')
        cmd = [
            './isp_glitch_simulator',
            '-i', str(intensity),
            '-s', str(seed)
        ]
        
        if chromatic:
            cmd.append('-c')
        if noise:
            cmd.append('-n')
        if latitude:
            cmd.append('-l')
        if poles:
            cmd.append('-p')
        if wrap:
            cmd.append('-w')
        
        cmd.extend([temp_frame, output_frame])
        subprocess.run(cmd, check=True)
        
        # Convert to JPG for web
        preview_file = OUTPUT_FOLDER / 'preview.jpg'
        subprocess.run(['convert', output_frame, str(preview_file)], check=True)
        
        # Cleanup
        os.unlink(temp_frame)
        os.unlink(output_frame)
        
        return jsonify({
            'success': True,
            'preview_file': 'preview.jpg',
            'message': 'Preview generated!'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/outputs/<path:filename>')
def serve_output(filename):
    """Serve output files"""
    return send_from_directory(OUTPUT_FOLDER, filename)

@app.route('/api/files', methods=['GET'])
def list_files():
    """List available input files"""
    files = []
    
    # Check assets folder
    assets = Path('assets')
    if assets.exists():
        for f in assets.glob('*'):
            if f.suffix.lower() in ['.mp4', '.mov', '.avi', '.jpg', '.png', '.ppm']:
                files.append({
                    'name': f.name,
                    'path': str(f),
                    'type': 'video' if f.suffix.lower() in ['.mp4', '.mov', '.avi'] else 'image',
                    'size': f.stat().st_size
                })
    
    return jsonify({'files': files})

if __name__ == '__main__':
    print("=" * 60)
    print("  OMAP3 ISP Glitch Simulator - Interactive Web UI")
    print("=" * 60)
    print("\n  Starting server at: http://localhost:5000")
    print("\n  Open this URL in your browser to access the interface")
    print("=" * 60)
    print()
    
    app.run(host='0.0.0.0', port=5000, debug=True)
