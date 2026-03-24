"""
Torso detection from pose keypoints
"""

import numpy as np
from config.settings import KEYPOINT_CONF_THRESH

# COCO keypoint indices
LEFT_SHOULDER = 5
RIGHT_SHOULDER = 6
LEFT_HIP = 11
RIGHT_HIP = 12

def calculate_torso_box(keypoints, img_shape):
    """
    Calculate torso bounding box from pose keypoints
    
    Args:
        keypoints: Keypoints from YOLO - can be tensor or numpy array
                   Expected shape: (17, 3) or (1, 17, 3)
        img_shape: Image shape (h, w)
    
    Returns:
        tuple: (torso_bbox, ok_flag) where ok_flag is True if all 4 points are valid
    """
    if keypoints is None:
        return None, False
    
    # Handle different keypoint formats
    if hasattr(keypoints, 'cpu'):
        keypoints = keypoints.cpu().numpy()
    
    # If shape is (1, 17, 3), take the first detection
    if len(keypoints.shape) == 3:
        if keypoints.shape[0] == 0:
            return None, False
        keypoints = keypoints[0]  # Take first person
    
    # Now keypoints should be (17, 3)
    if keypoints.shape[0] < 13:  # Need at least up to hip indices
        return None, False
    
    pts = []
    
    # Get the 4 keypoints: Left Shoulder, Right Shoulder, Left Hip, Right Hip
    for idx in [LEFT_SHOULDER, RIGHT_SHOULDER, LEFT_HIP, RIGHT_HIP]:
        if idx < len(keypoints):
            x = float(keypoints[idx][0])
            y = float(keypoints[idx][1])
            conf = float(keypoints[idx][2])
            
            # Only use keypoints with confidence above threshold
            if conf > KEYPOINT_CONF_THRESH:
                pts.append((int(x), int(y)))
            else:
                # If any keypoint is invalid, return None
                return None, False
    
    # Need all 4 points
    if len(pts) != 4:
        return None, False
    
    # Get min and max coordinates
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    
    tx1 = min(xs)
    ty1 = min(ys)
    tx2 = max(xs)
    ty2 = max(ys)
    
    # Add padding (15% of width and height)
    width = tx2 - tx1
    height = ty2 - ty1
    
    if width <= 0 or height <= 0:
        return None, False
    
    pad_x = int(width * 0.15)
    pad_y = int(height * 0.15)
    
    tx1 = max(0, tx1 - pad_x)
    tx2 = min(img_shape[1], tx2 + pad_x)
    ty1 = max(0, ty1 - pad_y)
    ty2 = min(img_shape[0], ty2 + pad_y)
    
    bbox = [int(tx1), int(ty1), int(tx2), int(ty2)]
    
    return bbox, True