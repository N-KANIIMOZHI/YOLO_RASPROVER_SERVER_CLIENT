from flask import Flask, render_template, Response, request, jsonify
import cv2
import numpy as np
import threading
import time
import requests

app = Flask(__name__)

# Store latest frame
latest_frame = None
frame_lock = threading.Lock()

# Store Raspberry Pi IP
raspberry_pi_ip = "192.168.15.158"
RASPBERRY_PI_PORT = 5000

# Auto movement flag
auto_move_active = False

@app.route('/')
def index():
    """Main page with video feed and controls"""
    return render_template('index.html')

@app.route('/rasp_app', methods=['GET', 'POST'])
def rasp_app():
    """Handle both frame receiving and commands"""
    global latest_frame, raspberry_pi_ip, auto_move_active
    
    if request.method == 'GET':
        # GET: Return the latest frame for video streaming
        if latest_frame is not None:
            with frame_lock:
                frame = latest_frame.copy()
            
            # Encode frame to JPEG
            ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if ret:
                return Response(
                    buffer.tobytes(),
                    mimetype='image/jpeg'
                )
        return Response(status=204)  # No content
    
    elif request.method == 'POST':
        # Check if this is a frame (image/jpeg) or command (application/json)
        content_type = request.headers.get('Content-Type', '')
        
        if 'image/jpeg' in content_type:
            # This is a frame from Raspberry Pi
            try:
                # Read image data
                frame_data = request.data
                
                # Convert to numpy array and decode
                nparr = np.frombuffer(frame_data, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if frame is not None:
                    with frame_lock:
                        latest_frame = frame
                    return jsonify({"status": "frame_received"}), 200
                else:
                    return jsonify({"status": "error", "message": "Invalid frame"}), 400
                    
            except Exception as e:
                print(f"Error receiving frame: {e}")
                return jsonify({"status": "error", "message": str(e)}), 500
        
        elif 'application/json' in content_type:
            # This is a command from web interface
            try:
                data = request.json
                
                # Check if this is auto move toggle
                if 'enable_auto' in data:
                    auto_move_active = data['enable_auto']
                    if auto_move_active:
                        # Start auto movement thread if not running
                        if not hasattr(app, 'auto_thread') or not app.auto_thread.is_alive():
                            app.auto_thread = threading.Thread(target=auto_move_loop, daemon=True)
                            app.auto_thread.start()
                        return jsonify({"status": "auto_move_started", "active": True})
                    else:
                        return jsonify({"status": "auto_move_stopped", "active": False})
                
                # Regular movement command
                left = data.get('left', 0)
                right = data.get('right', 0)
                
                # Forward command to Raspberry Pi
                if raspberry_pi_ip:
                    try:
                        response = requests.post(
                            f'http://{raspberry_pi_ip}:{RASPBERRY_PI_PORT}/command',
                            json={"left": left, "right": right},
                            timeout=2
                        )
                        return jsonify(response.json())
                    except Exception as e:
                        return jsonify({"status": "error", "message": str(e)}), 500
                else:
                    return jsonify({"status": "error", "message": "Raspberry Pi not connected"}), 400
                    
            except Exception as e:
                print(f"Error processing command: {e}")
                return jsonify({"status": "error", "message": str(e)}), 500
        
        else:
            return jsonify({"status": "error", "message": "Unsupported content type"}), 415

@app.route('/register', methods=['POST'])
def register():
    """Register Raspberry Pi client"""
    global raspberry_pi_ip
    data = request.json
    raspberry_pi_ip = data.get('ip')
    print(f"✅ Raspberry Pi registered at: {raspberry_pi_ip}")
    return jsonify({"status": "registered", "ip": raspberry_pi_ip})

def auto_move_loop():
    """Send forward command every 15 seconds"""
    global auto_move_active, raspberry_pi_ip
    
    while True:
        time.sleep(15)
        if auto_move_active and raspberry_pi_ip:
            try:
                print("🤖 Auto moving forward...")
                response = requests.post(
                    f'http://{raspberry_pi_ip}:{RASPBERRY_PI_PORT}/command',
                    json={"left": 0.1, "right": 0.1},
                    timeout=2
                )
                print(f"✅ Auto command sent: {response.json()}")
            except Exception as e:
                print(f"❌ Failed to send auto command: {e}")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
