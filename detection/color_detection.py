"""
Color detection functions for target tracking
"""

import cv2
import numpy as np
from config.colors import HSV_RANGES, SV_THRESHOLDS

def detect_black_white_lab(img, color):
    """
    Detect black or white colors using LAB color space
    
    Args:
        img: Input image ROI
        color: Target color ('black' or 'white')
    
    Returns:
        tuple: (is_match, color_info)
    """
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    L, A, B = cv2.split(lab)
    H, S, V = cv2.split(hsv)
    mean_L = int(np.mean(L))
    mean_S = int(np.mean(S))
    mean_V = int(np.mean(V))
    
    if color == "black":
        return (mean_L < 60 and mean_S < 60 and mean_V < 60), ("LAB", mean_L, mean_S, mean_V)
    if color == "white":
        return (mean_L > 180 and mean_S < 80 and mean_V > 200), ("LAB", mean_L, mean_S, mean_V)
    return False, None

def detect_color_and_hsv(img, color, thresh=0.06):
    """
    Detect color using HSV ranges
    
    Args:
        img: Input image ROI
        color: Target color
        thresh: Minimum ratio threshold
    
    Returns:
        tuple: (is_match, (h, s, v))
    """
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    
    if color == "red":
        l1, u1 = HSV_RANGES["red"]
        l2, u2 = HSV_RANGES["red2"]
        mask = cv2.inRange(hsv, np.array(l1), np.array(u1)) | \
               cv2.inRange(hsv, np.array(l2), np.array(u2))
    elif color in HSV_RANGES:
        lower, upper = HSV_RANGES[color]
        mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
    else:
        return False, None

    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    ratio = cv2.countNonZero(mask) / (img.shape[0] * img.shape[1])
    
    if ratio < thresh:
        return False, None

    hsv_pixels = hsv[mask > 0]
    h, s, v = map(int, np.mean(hsv_pixels, axis=0))
    
    if color in SV_THRESHOLDS:
        sv = SV_THRESHOLDS[color]
        if s < sv["s_min"] or v < sv["v_min"]:
            return False, None

    return True, (h, s, v)

def detect_color(img, color):
    """
    Main color detection function
    
    Args:
        img: Input image ROI
        color: Target color
    
    Returns:
        tuple: (is_match, color_info)
    """
    if color in ["black", "white"]:
        return detect_black_white_lab(img, color)
    return detect_color_and_hsv(img, color)

def check_torso_color(frame, torso_bbox, target_color):
    """
    Check if torso region matches target color
    
    Args:
        frame: Full frame
        torso_bbox: Torso bounding box [x1, y1, x2, y2]
        target_color: Target color to check
    
    Returns:
        tuple: (is_match, color_info)
    """
    if torso_bbox is None:
        return False, None
    
    x1, y1, x2, y2 = torso_bbox
    x1 = max(0, x1)
    y1 = max(0, y1)
    x2 = min(frame.shape[1], x2)
    y2 = min(frame.shape[0], y2)
    
    if x2 <= x1 or y2 <= y1:
        return False, None
    
    torso_roi = frame[y1:y2, x1:x2]
    if torso_roi.size == 0:
        return False, None
    
    is_match, color_info = detect_color(torso_roi, target_color)
    return is_match, color_info