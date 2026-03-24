"""
YOLO model loader with GPU support
"""

from ultralytics import YOLO
import torch
from config.settings import MODEL_PATH_POSE, MODEL_PATH_OBJ, DETECTION_ENABLE, IMAGE_SIZE

def load_models():
    """
    Load YOLO models
    
    Returns:
        dict: Dictionary containing model instances
    """
    models = {}
    
    # Check GPU availability
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"Using device: {device}")
    print(f"Image size: {IMAGE_SIZE}x{IMAGE_SIZE}")
    
    try:
        # Load pose model with image size
        print(f"Loading pose model from {MODEL_PATH_POSE}...")
        pose_model = YOLO(MODEL_PATH_POSE)
        # Set inference size
        pose_model.overrides['imgsz'] = IMAGE_SIZE
        models['pose'] = pose_model
        
        # Load object detection model if enabled
        if DETECTION_ENABLE:
            print(f"Loading object detection model from {MODEL_PATH_OBJ}...")
            obj_model = YOLO(MODEL_PATH_OBJ)
            obj_model.overrides['imgsz'] = IMAGE_SIZE
            models['obj'] = obj_model
        else:
            models['obj'] = None
            print("Object detection: DISABLED")
        
        print(f"Models loaded successfully on {device}!")
        
        return models
        
    except Exception as e:
        print(f"Error loading models: {e}")
        return None