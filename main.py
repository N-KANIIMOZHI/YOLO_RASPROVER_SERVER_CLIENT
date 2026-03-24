# #!/usr/bin/env python3
# """
# Main entry point for YOLO11s GPU Tracking System

# This system tracks people using YOLO11s pose estimation with GPU acceleration,
# locks onto a target color, and calculates wheel speeds for robot control.

# Usage:
#     python main.py --color yellow    # Track yellow color
#     python main.py --color red       # Track red color
#     python main.py --help            # Show help
# """

# import argparse
# import sys
# import os

# # Add project root to path if needed
# sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# from pipeline.processor import Pipeline
# from config.settings import TARGET_COLOR, AVAILABLE_COLORS
# from utils.logger import setup_loggers


# def parse_arguments():
#     """Parse command line arguments"""
#     parser = argparse.ArgumentParser(
#         description='YOLO11s GPU Tracking System for Robot Control',
#         formatter_class=argparse.RawDescriptionHelpFormatter,
#         epilog="""
# Examples:
#   python main.py --color yellow      # Track yellow color
#   python main.py --color red         # Track red color
#   python main.py --color blue        # Track blue color
#   python main.py --help              # Show this help message

# Available colors: red, green, blue, yellow, violet, orange, black, white

# Frame Pattern:
#   When DETECTION_ENABLE = True:  ODD frames = Object Detection, EVEN frames = Pose
#   When DETECTION_ENABLE = False: EVEN frames = Pose, ODD frames = SKIP

# Controls:
#   q - Quit
#   s - Save screenshot
#   p - Print status
#         """
#     )
    
#     parser.add_argument(
#         '--color',
#         type=str,
#         default=TARGET_COLOR,
#         choices=AVAILABLE_COLORS,
#         help=f'Target color to track (default: {TARGET_COLOR})'
#     )
    
#     return parser.parse_args()


# def main():
#     """Main function"""
#     print("\n" + "="*60)
#     print("YOLO11s GPU Tracking System")
#     print("="*60)
    
#     # Parse command line arguments
#     args = parse_arguments()
    
#     print(f"\nCommand: python main.py --color {args.color}")
    
#     # Setup loggers
#     inference_logger, actions_logger = setup_loggers()
    
#     # Create and run pipeline
#     try:
#         pipeline = Pipeline(
#             target_color=args.color,
#             inference_logger=inference_logger,
#             actions_logger=actions_logger
#         )
        
#         pipeline.run()
        
#     except Exception as e:
#         print(f"\n✗ Error: {e}")
#         import traceback
#         traceback.print_exc()
#         sys.exit(1)
    
#     finally:
#         print("\n" + "="*60)
#         print("System Shutdown Complete")
#         print("="*60)


# if __name__ == "__main__":
#     main()




# """
# Main entry point with Flask server to receive frames from Raspberry Pi
# """

# import argparse
# import sys
# import os
# import threading
# import cv2
# import numpy as np
# from flask import Flask, render_template, Response, request, jsonify
# import time

# # Add project root to path if needed
# sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# from pipeline.processor import Pipeline
# from config.settings import TARGET_COLOR, AVAILABLE_COLORS, DISPLAY_DETECTION_SCREEN
# from utils.logger import setup_loggers

# # Flask app
# app = Flask(__name__)

# # Global frame storage
# current_frame = None
# processed_frame = None  # Store the processed frame with visualizations
# frame_lock = threading.Lock()
# pipeline_instance = None
# processing_active = True


# @app.route('/')
# def index():
#     """Simple web page to view the processed video stream"""
#     return render_template('index.html')


# @app.route('/upload', methods=['POST'])
# def upload_frame():
#     """Receive frame from Raspberry Pi client"""
#     global current_frame
    
#     if 'image' not in request.files:
#         return jsonify({'error': 'No image file'}), 400
    
#     file = request.files['image']
    
#     try:
#         # Read image data
#         img_bytes = file.read()
#         nparr = np.frombuffer(img_bytes, np.uint8)
#         frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
#         if frame is None:
#             return jsonify({'error': 'Invalid image'}), 400
        
#         # Store frame for processing
#         with frame_lock:
#             current_frame = frame
        
#         return jsonify({'status': 'ok'}), 200
        
#     except Exception as e:
#         print(f"Error receiving frame: {e}")
#         return jsonify({'error': str(e)}), 500


# @app.route('/video_feed')
# def video_feed():
#     """Video feed endpoint for web display - shows processed frames with detections"""
#     return Response(generate_frames(),
#                    mimetype='multipart/x-mixed-replace; boundary=frame')


# def generate_frames():
#     """Generate frames for video feed - sends processed frames with visualizations"""
#     global processed_frame
    
#     while processing_active:
#         with frame_lock:
#             if processed_frame is not None:
#                 # Make a copy to avoid issues
#                 frame_copy = processed_frame.copy()
#             else:
#                 frame_copy = None
        
#         if frame_copy is not None:
#             # Encode frame
#             ret, buffer = cv2.imencode('.jpg', frame_copy, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if ret:
#                 yield (b'--frame\r\n'
#                        b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
#         else:
#             # Wait if no frame
#             time.sleep(0.05)


# @app.route('/status')
# def status():
#     """Get processing status with FPS info"""
#     global pipeline_instance
#     if pipeline_instance:
#         return jsonify({
#             'running': True,
#             'frame_count': pipeline_instance.frame_count,
#             'processed_count': pipeline_instance.processed_count,
#             'current_fps': pipeline_instance.current_fps,
#             'avg_fps': pipeline_instance.avg_fps,
#             'track_count': len(pipeline_instance.tracks),
#             'target_color': pipeline_instance.target_color
#         })
#     return jsonify({'running': False})


# def run_flask():
#     """Run Flask app in separate thread"""
#     app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)


# def get_current_frame():
#     """Function to get the latest frame for the pipeline"""
#     global current_frame
#     with frame_lock:
#         if current_frame is not None:
#             return current_frame.copy()
#     return None


# def set_processed_frame(frame):
#     """Store the processed frame for web display"""
#     global processed_frame
#     with frame_lock:
#         if frame is not None:
#             processed_frame = frame.copy()


# def parse_arguments():
#     """Parse command line arguments"""
#     parser = argparse.ArgumentParser(
#         description='YOLO11s GPU Tracking System with Flask Receiver'
#     )
    
#     parser.add_argument(
#         '--color',
#         type=str,
#         default=TARGET_COLOR,
#         choices=AVAILABLE_COLORS,
#         help=f'Target color to track (default: {TARGET_COLOR})'
#     )
    
#     return parser.parse_args()


# def main():
#     """Main function"""
#     global pipeline_instance, processing_active
    
#     print("\n" + "="*60)
#     print("YOLO11s GPU Tracking System with Flask Receiver")
#     print("="*60)
    
#     # Parse command line arguments
#     args = parse_arguments()
    
#     print(f"\nCommand: python main.py --color {args.color}")
#     print(f"Flask server starting on: http://0.0.0.0:5000")
#     print(f"Raspberry Pi should send frames to: http://192.168.15.107:5000/upload")
    
#     # Setup loggers
#     inference_logger, actions_logger = setup_loggers()
    
#     # Start Flask in background thread
#     flask_thread = threading.Thread(target=run_flask, daemon=True)
#     flask_thread.start()
    
#     print("✓ Flask server started")
    
#     # Create pipeline with frame getter function and processed frame callback
#     pipeline_instance = Pipeline(
#         target_color=args.color,
#         inference_logger=inference_logger,
#         actions_logger=actions_logger,
#         frame_getter=get_current_frame,
#         processed_frame_callback=set_processed_frame  # Pass callback for processed frames
#     )
    
#     print("\n✓ Processing pipeline ready")
#     print("Waiting for frames from Raspberry Pi...\n")
#     print("🌐 View processed stream at: http://192.168.15.107:5000")
    
#     # Run processing pipeline
#     try:
#         pipeline_instance.run()
#     except KeyboardInterrupt:
#         print("\n\nShutting down...")
#     except Exception as e:
#         print(f"\n✗ Error: {e}")
#         import traceback
#         traceback.print_exc()
#     finally:
#         processing_active = False
#         print("\n" + "="*60)
#         print("System Shutdown Complete")
#         print("="*60)


# if __name__ == "__main__":
#     main()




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
processed_frame = None  # Store the processed frame with visualizations
frame_lock = threading.Lock()
pipeline_instance = None
processing_active = True
latest_wheel_commands = {'lwheel_speed': 0.0, 'rwheel_speed': 0.0}  # Store latest wheel commands
wheel_lock = threading.Lock()


@app.route('/')
def index():
    """Simple web page to view the processed video stream"""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_frame():
    """Receive frame from Raspberry Pi client and return wheel commands"""
    global current_frame, latest_wheel_commands
    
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
        
        # Get the latest wheel commands
        with wheel_lock:
            lwheel = latest_wheel_commands['lwheel_speed']
            rwheel = latest_wheel_commands['rwheel_speed']
        
        # Return wheel commands in response
        return jsonify({
            'status': 'ok',
            'lwheel_speed': lwheel,
            'rwheel_speed': rwheel
        }), 200
        
    except Exception as e:
        print(f"Error receiving frame: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/video_feed')
def video_feed():
    """Video feed endpoint for web display - shows processed frames with detections"""
    return Response(generate_frames(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')


def generate_frames():
    """Generate frames for video feed - sends processed frames with visualizations"""
    global processed_frame
    
    while processing_active:
        with frame_lock:
            if processed_frame is not None:
                # Make a copy to avoid issues
                frame_copy = processed_frame.copy()
            else:
                frame_copy = None
        
        if frame_copy is not None:
            # Encode frame
            ret, buffer = cv2.imencode('.jpg', frame_copy, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        else:
            # Wait if no frame
            time.sleep(0.05)


@app.route('/status')
def status():
    """Get processing status with FPS info"""
    global pipeline_instance
    if pipeline_instance:
        return jsonify({
            'running': True,
            'frame_count': pipeline_instance.frame_count,
            'processed_count': pipeline_instance.processed_count,
            'current_fps': pipeline_instance.current_fps,
            'avg_fps': pipeline_instance.avg_fps,
            'track_count': len(pipeline_instance.tracks),
            'target_color': pipeline_instance.target_color,
            'lwheel_speed': latest_wheel_commands['lwheel_speed'],
            'rwheel_speed': latest_wheel_commands['rwheel_speed']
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


def update_wheel_commands(control_cmd):
    """Update the latest wheel commands"""
    global latest_wheel_commands
    if control_cmd:
        with wheel_lock:
            latest_wheel_commands['lwheel_speed'] = control_cmd.get('left_wheel_ms', 0.0)
            latest_wheel_commands['rwheel_speed'] = control_cmd.get('right_wheel_ms', 0.0)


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
    print("YOLO11s GPU Tracking System with Flask Receiver")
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
    
    # Create custom callback to update wheel commands
    def pipeline_callback(control_cmd):
        """Callback to update wheel commands from pipeline"""
        update_wheel_commands(control_cmd)
        # Also send to web display
        # The processed frame is already being sent via set_processed_frame
    
    # Create pipeline with frame getter function and callbacks
    pipeline_instance = Pipeline(
        target_color=args.color,
        inference_logger=inference_logger,
        actions_logger=actions_logger,
        frame_getter=get_current_frame,
        processed_frame_callback=set_processed_frame,
        control_cmd_callback=pipeline_callback  # Pass callback for control commands
    )
    
    print("\n✓ Processing pipeline ready")
    print("Waiting for frames from Raspberry Pi...\n")
    print("🌐 View processed stream at: http://192.168.15.107:5000")
    print("🤖 Wheel commands will be sent back to Raspberry Pi in /upload response\n")
    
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