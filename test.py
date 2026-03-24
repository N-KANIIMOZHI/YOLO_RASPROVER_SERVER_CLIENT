"""
Test script to verify keypoints and torso detection
"""

import cv2
from ultralytics import YOLO
import numpy as np

# COCO keypoint indices
LEFT_SHOULDER = 5
RIGHT_SHOULDER = 6
LEFT_HIP = 11
RIGHT_HIP = 12

# Load model
model = YOLO('weights/yolo11s-pose.pt')

# Open camera
cap = cv2.VideoCapture(0)

print("Press 'q' to quit")
print("Press 't' to test torso detection on current frame")

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    # Run inference
    results = model(frame, conf=0.5)
    
    if len(results) > 0 and results[0].keypoints is not None:
        keypoints_data = results[0].keypoints
        
        # Get the actual keypoints array
        # YOLO returns shape (num_detections, 17, 3)
        if hasattr(keypoints_data, 'data'):
            kp_array = keypoints_data.data.cpu().numpy()
        else:
            kp_array = keypoints_data.cpu().numpy()
        
        boxes = results[0].boxes
        
        # Iterate over each detected person
        for i in range(kp_array.shape[0]):
            kp = kp_array[i]  # Shape: (17, 3)
            
            # Get the 4 keypoints
            pts = []
            valid = True
            
            for idx in [LEFT_SHOULDER, RIGHT_SHOULDER, LEFT_HIP, RIGHT_HIP]:
                x = float(kp[idx][0])
                y = float(kp[idx][1])
                conf = float(kp[idx][2])
                
                if conf > 0.3:
                    pts.append((int(x), int(y)))
                else:
                    valid = False
                    break
            
            if valid and len(pts) == 4:
                # Draw keypoints
                for pt in pts:
                    cv2.circle(frame, pt, 5, (0, 255, 0), -1)
                
                # Draw torso box
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
                
                # Add padding
                width = x2 - x1
                height = y2 - y1
                pad_x = int(width * 0.15)
                pad_y = int(height * 0.15)
                
                x1 = max(0, x1 - pad_x)
                x2 = min(frame.shape[1], x2 + pad_x)
                y1 = max(0, y1 - pad_y)
                y2 = min(frame.shape[0], y2 + pad_y)
                
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 255), 2)
                
                # Draw ID if available
                if boxes is not None and i < len(boxes):
                    track_id = boxes[i].id
                    if track_id is not None:
                        cv2.putText(frame, f"ID:{int(track_id[0])}", (x1, y1-10),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    cv2.imshow('Torso Test', frame)
    
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('t'):
        print("Torso detection test - check the yellow rectangle!")

cap.release()
cv2.destroyAllWindows()




#!/usr/bin/env python3
"""
Simple test client without robot hardware
"""

import cv2
import time
import requests
import sys

# Configuration
SERVER_URL = "http://192.168.15.107:5000/upload"
CAMERA_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
JPEG_QUALITY = 80
SEND_INTERVAL_SEC = 0.05
REQUEST_TIMEOUT_SEC = 0.5

def main():
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("Error: Failed to open camera")
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    
    print(f"\n{'='*60}")
    print(f"📷 Test Client (No Robot Control)")
    print(f"{'='*60}")
    print(f"Camera: {FRAME_WIDTH}x{FRAME_HEIGHT}")
    print(f"Server: {SERVER_URL}")
    print(f"Press Ctrl+C to stop")
    print(f"{'='*60}\n")
    
    frame_count = 0
    start_time = time.time()
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Camera read failed, retrying...")
                time.sleep(0.2)
                continue
            
            success, encoded = cv2.imencode(
                ".jpg", 
                frame, 
                [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
            )
            
            if not success:
                continue
            
            files = {"image": ("frame.jpg", encoded.tobytes(), "image/jpeg")}
            
            try:
                response = requests.post(
                    SERVER_URL,
                    files=files,
                    timeout=REQUEST_TIMEOUT_SEC
                )
                
                if response.status_code == 200:
                    data = response.json()
                    lwheel = data.get("lwheel_speed", 0.0)
                    rwheel = data.get("rwheel_speed", 0.0)
                    
                    frame_count += 1
                    
                    if frame_count % 30 == 0:
                        elapsed = time.time() - start_time
                        fps = frame_count / elapsed
                        print(f"\rFrame: {frame_count:4d} | FPS: {fps:5.1f} | "
                              f"L: {lwheel:6.3f} R: {rwheel:6.3f} m/s", end="")
                    
            except Exception as e:
                print(f"\n✗ Error: {e}")
            
            time.sleep(SEND_INTERVAL_SEC)
            
    except KeyboardInterrupt:
        print("\n\nStopping...")
    finally:
        cap.release()
        print("Done.")

if __name__ == "__main__":
    main()