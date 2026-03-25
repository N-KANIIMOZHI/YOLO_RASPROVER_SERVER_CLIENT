"""
Configuration settings for YOLO11s GPU Tracking System
"""

# ==================== LOGGING CONFIGURATION ====================
ENABLE_INFERENCE_LOG = False
ENABLE_ACTIONS_LOG = False

# ==================== DISPLAY CONFIGURATION ====================
DISPLAY_DETECTION_SCREEN = False  # Set to False to completely disable OpenCV display

# ==================== DETECTION CONFIGURATION ====================
DETECTION_ENABLE = False  # Enable/disable object detection (in addition to pose)
# When False: Only pose detection on even frames
# When True: Object detection on odd frames + Pose detection on even frames

# ==================== IMAGE SIZE CONFIGURATION ====================
# YOLO input image size (width, height) - affects speed significantly
# Options: 320, 416, 512, 640, 768, 832, 1024, 1280
# Larger = more accurate but slower, Smaller = faster but less accurate
IMAGE_SIZE = 448  # Default YOLO size - good balance of speed and accuracy
# For faster performance on GPU: 320 or 416
# For maximum accuracy: 640 or 768



# ==================== MODEL CONFIGURATION ====================
MODEL_PATH_POSE = "weights/yolo11s-pose.pt"
MODEL_PATH_OBJ = "weights/yolo11s.pt"  # Object detection model (if DETECTION_ENABLE=True)

# Confidence thresholds
CONFIDENCE_THRESH = 0.5  # YOLO confidence threshold
IOU_THRESHOLD = 0.5       # YOLO IoU threshold for NMS

# ==================== POSE KEYPOINTS ====================
SHOULDER_INDICES = [5, 6]   # COCO keypoint indices for shoulders
HIP_INDICES = [11, 12]      # COCO keypoint indices for hips
KEYPOINT_CONF_THRESH = 0.3  # Minimum keypoint confidence

# ==================== OBJECT DETECTION CLASSES ====================
OBJ_TARGET_CLASSES = {
    56: 'chair', 
    39: 'bottle',
    67: 'cellphone',
    58: 'potted plant',
    24: 'Backpack'
}

# ==================== ROBOT CONTROL CONFIGURATION ====================
TARGET_COLOR = "orange"
ROBOT_MAX_SPEED_MS = 0.555
ROBOT_MAX_SPEED_KMH = 2.0
ROBOT_MAX_ANGULAR_RAD = 0.8
ROBOT_MAX_ANGULAR_DEG = 45.8
TARGET_ROWS = 4
SCREEN_ROWS = 6

Kp_linear = 0.25
Kp_angular = 0.4
LINEAR_DEAD_ZONE = 0.2
ANGULAR_DEAD_ZONE = 0.05
STOP_ROWS = 5.0
MIN_ROWS = 2.0

# ==================== WHEEL CONFIGURATION ====================
WHEEL_BASE = 0.127  # Distance between left and right wheels in meters
WHEEL_RADIUS = 0.0325  # Wheel radius in meters (optional, for RPM calculation)
WHEEL_GAIN = 1.0  # Gain factor for wheel speed calculation (K value)


# ==================== GIMBAL SPEED CONTROL ====================
# No PID gains needed! Just direct speed control
GIMBAL_MAX_PAN_SPEED = 45.0    # deg/s
GIMBAL_MAX_TILT_SPEED = 30.0   # deg/s
GIMBAL_PAN_GAIN = 0.8          # How responsive
GIMBAL_TILT_GAIN = 0.6
GIMBAL_PAN_DEAD_ZONE_PX = 50   # Don't move if error < 50 pixels
GIMBAL_TILT_DEAD_ZONE_PX = 30  # Don't move if error < 30 pixels
GIMBAL_SMOOTHING = 0.85 # Smoothing factor for gimbal movement

# ==================== COLOR LOCK CONFIGURATION ====================
COLOR_LOCK_FRAMES = 5
COLOR_LOCK_THRESHOLD = 4
COLOR_LOCK_GRACE_FRAMES = 3

# ==================== TRACK PERSISTENCE ====================
TRACK_GRACE_SECONDS = 2.0  # How long to keep tracks after person leaves

# ==================== FRAME SOURCE (RASP/FLASK) ====================
# Processor no longer captures from webcam. It pulls frames from the HTTP server that receives
# frames from the Rasprover camera.
#
# Your `server.py` exposes `GET /rasp_app`:
#   - returns `image/jpeg` with the latest frame
#   - returns HTTP 204 when no frame is available yet

# Available colors for argument parsing
AVAILABLE_COLORS = ['red', 'green', 'blue', 'yellow', 'violet', 'orange', 'black', 'white']