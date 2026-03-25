#!/usr/bin/env python3
"""
Main entry point with Flask server to receive frames from Raspberry Pi
"""

import argparse
import sys
import os
import threading
import cv2
import numpy as np
from flask import Flask, render_template, Response, request, jsonify
import time

# Add project root to path if needed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pipeline.processor import Pipeline
from config.settings import TARGET_COLOR, AVAILABLE_COLORS, DISPLAY_DETECTION_SCREEN
from utils.logger import setup_loggers

# Flask app
app = Flask(__name__)

# Global frame storage
current_frame = None
processed_frame = None
frame_lock = threading.Lock()
pipeline_instance = None
processing_active = True

# Command storage
latest_commands = {
    'lwheel_speed': 0.0,
    'rwheel_speed': 0.0,
    'gimbal_angle_x': 0.0,
    'gimbal_angle_y': 0.0
}
commands_lock = threading.Lock()


@app.route('/')
def index():
    """Simple web page to view the processed video stream"""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_frame():
    """Receive frame from Raspberry Pi client and return wheel + gimbal commands"""
    global current_frame, latest_commands
    
    if 'image' not in request.files:
        return jsonify({'error': 'No image file'}), 400
    
    file = request.files['image']
    
    try:
        # Read image data
        img_bytes = file.read()
        nparr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({'error': 'Invalid image'}), 400
        
        # Store frame for processing
        with frame_lock:
            current_frame = frame
        
        # Get the latest commands
        with commands_lock:
            lwheel = latest_commands['lwheel_speed']
            rwheel = latest_commands['rwheel_speed']
            gimbal_x = latest_commands['gimbal_angle_x']
            gimbal_y = latest_commands['gimbal_angle_y']
        
        # Return all commands in response
        return jsonify({
            'status': 'ok',
            'lwheel_speed': lwheel,
            'rwheel_speed': rwheel,
            'gimbal_angle_x': gimbal_x,
            'gimbal_angle_y': gimbal_y
        }), 200
        
    except Exception as e:
        print(f"Error receiving frame: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/video_feed')
def video_feed():
    """Video feed endpoint for web display"""
    return Response(generate_frames(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')


def generate_frames():
    """Generate frames for video feed"""
    global processed_frame
    
    while processing_active:
        with frame_lock:
            if processed_frame is not None:
                frame_copy = processed_frame.copy()
            else:
                frame_copy = None
        
        if frame_copy is not None:
            ret, buffer = cv2.imencode('.jpg', frame_copy, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        else:
            time.sleep(0.05)


@app.route('/status')
def status():
    """Get processing status with FPS info and commands"""
    global pipeline_instance, latest_commands
    if pipeline_instance:
        return jsonify({
            'running': True,
            'frame_count': pipeline_instance.frame_count,
            'processed_count': pipeline_instance.processed_count,
            'current_fps': pipeline_instance.current_fps,
            'avg_fps': pipeline_instance.avg_fps,
            'track_count': len(pipeline_instance.tracks),
            'target_color': pipeline_instance.target_color,
            'lwheel_speed': latest_commands['lwheel_speed'],
            'rwheel_speed': latest_commands['rwheel_speed'],
            'gimbal_x': latest_commands['gimbal_angle_x'],
            'gimbal_y': latest_commands['gimbal_angle_y']
        })
    return jsonify({'running': False})


def run_flask():
    """Run Flask app in separate thread"""
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)


def get_current_frame():
    """Function to get the latest frame for the pipeline"""
    global current_frame
    with frame_lock:
        if current_frame is not None:
            return current_frame.copy()
    return None


def set_processed_frame(frame):
    """Store the processed frame for web display"""
    global processed_frame
    with frame_lock:
        if frame is not None:
            processed_frame = frame.copy()


def update_commands(control_cmd):
    """Update the latest wheel and gimbal commands"""
    global latest_commands
    if control_cmd:
        with commands_lock:
            # Wheel commands (same as before)
            latest_commands['lwheel_speed'] = control_cmd.get('left_wheel_ms', 0.0)
            latest_commands['rwheel_speed'] = control_cmd.get('right_wheel_ms', 0.0)
            
            # Gimbal commands - NOW SENDING SPEEDS, NOT ANGLES!
            # Send pan_speed and tilt_speed directly to gimbal
            latest_commands['gimbal_angle_x'] = control_cmd.get('gimbal_pan_speed', 0.0)   # This is now SPEED
            latest_commands['gimbal_angle_y'] = control_cmd.get('gimbal_tilt_speed', 0.0)  # This is now SPEED

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='YOLO11s GPU Tracking System with Flask Receiver'
    )
    
    parser.add_argument(
        '--color',
        type=str,
        default=TARGET_COLOR,
        choices=AVAILABLE_COLORS,
        help=f'Target color to track (default: {TARGET_COLOR})'
    )
    
    return parser.parse_args()


def main():
    """Main function"""
    global pipeline_instance, processing_active
    
    print("\n" + "="*60)
    print("YOLO11s GPU Tracking System with Gimbal Control")
    print("="*60)
    
    # Parse command line arguments
    args = parse_arguments()
    
    print(f"\nCommand: python main.py --color {args.color}")
    print(f"Flask server starting on: http://0.0.0.0:5000")
    print(f"Raspberry Pi should send frames to: http://192.168.15.107:5000/upload")
    
    # Setup loggers
    inference_logger, actions_logger = setup_loggers()
    
    # Start Flask in background thread
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    
    print("✓ Flask server started")
    
    # Create command callback
    def command_callback(control_cmd):
        update_commands(control_cmd)
    
    # Create pipeline with frame getter and callbacks
    pipeline_instance = Pipeline(
        target_color=args.color,
        inference_logger=inference_logger,
        actions_logger=actions_logger,
        frame_getter=get_current_frame,
        processed_frame_callback=set_processed_frame,
        control_cmd_callback=command_callback  # Single callback for all commands
    )
    
    print("\n✓ Processing pipeline ready")
    print("Waiting for frames from Raspberry Pi...\n")
    print("🌐 View processed stream at: http://192.168.15.107:5000")
    print("🤖 Wheel commands and gimbal angles will be sent back to Raspberry Pi\n")
    
    # Run processing pipeline
    try:
        pipeline_instance.run()
    except KeyboardInterrupt:
        print("\n\nShutting down...")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        processing_active = False
        print("\n" + "="*60)
        print("System Shutdown Complete")
        print("="*60)


if __name__ == "__main__":
    main()