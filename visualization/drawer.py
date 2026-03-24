"""
Drawing and visualization functions
"""

import cv2
import numpy as np
from config.settings import SCREEN_ROWS, TARGET_ROWS
from config.colors import COLORS

def draw_tracked_detections(image, tracks, target_color, controller_cmd=None):
    """
    Draw tracked detections on image
    
    Args:
        image: Input image
        tracks: List of tracks
        target_color: Target color being tracked
        controller_cmd: Controller command dictionary
    
    Returns:
        tuple: (image, matched_count, locked_count, obj_count, pose_count)
    """
    h, w = image.shape[:2]
    matched_count = 0
    locked_count = 0
    obj_count = 0
    pose_count = 0
    row_height = h / SCREEN_ROWS
    
    # Draw row divisions
    for i in range(1, SCREEN_ROWS):
        y = int(i * row_height)
        cv2.line(image, (0, y), (w, y), (100, 100, 100), 1)
        cv2.putText(image, f"Row {i-SCREEN_ROWS//2}", (5, y-5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.3, (150, 150, 150), 1)
    
    # Draw center line
    cv2.line(image, (w//2, 0), (w//2, h), (0, 255, 0), 2)
    
    # Draw target zone (rows 2-4 for target)
    target_top = int(2 * row_height)
    target_bottom = int(TARGET_ROWS * row_height)
    overlay = image.copy()
    cv2.rectangle(overlay, (0, target_top), (w, target_bottom), (0, 255, 0), -1)
    cv2.addWeighted(overlay, 0.1, image, 0.9, 0, image)
    cv2.rectangle(image, (0, target_top), (w, target_bottom), (0, 255, 0), 1)
    
    # Draw tracks
    for track in tracks:
        bbox = track.bbox
        track_id = track.track_id
        
        pose_count += 1
        
        # Determine color based on lock status
        if track.color_lock_active:
            color = COLORS['torso_locked']  # Orange
            locked_count += 1
            matched_count += 1
        elif track.torso_color_matched:
            color = COLORS['torso_matched']  # Yellow
            matched_count += 1
        else:
            # Generate consistent color based on track ID
            np.random.seed(track_id)
            color = tuple(np.random.randint(100, 255, 3).tolist())
        
        # Draw bounding box
        cv2.rectangle(image, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)
        
        # Draw label
        label = f"ID:{track_id}"
        if track.color_lock_active:
            label += f" 🔒{target_color}"
        elif track.torso_color_matched:
            label += f" ✓{target_color}"
        
        label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
        
        cv2.rectangle(image, 
                     (bbox[0], bbox[1] - label_size[1] - 10),
                     (bbox[0] + label_size[0], bbox[1]),
                     color, -1)
        
        cv2.putText(image, label, (bbox[0], bbox[1] - 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        # Draw torso if available
        if track.torso_bbox is not None:
            torso = track.torso_bbox
            
            # Validate torso box
            if torso[2] > torso[0] and torso[3] > torso[1]:
                # Choose color based on lock status
                if track.color_lock_active:
                    torso_color = (0, 165, 255)  # Orange for locked
                    thickness = 3
                elif track.torso_color_matched:
                    torso_color = (0, 255, 255)  # Yellow for matched
                    thickness = 2
                else:
                    torso_color = (255, 0, 255)  # Magenta for no match
                    thickness = 1
                
                cv2.rectangle(image, (torso[0], torso[1]), (torso[2], torso[3]), 
                            torso_color, thickness)
                
                torso_label = f"torso-{track_id}"
                if track.color_lock_active:
                    torso_label += f" 🔒"
                elif track.torso_color_matched:
                    torso_label += f" ✓"
                
                cv2.putText(image, torso_label, (torso[0], torso[1] - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, torso_color, 1)
    
    # Draw controller info
    if controller_cmd:
        info_y = 150
        info_x = 10
        
        overlay = image.copy()
        cv2.rectangle(overlay, (5, info_y-20), (380, info_y+130), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.5, image, 0.5, 0, image)
        
        cv2.putText(image, f"Linear: {controller_cmd['linear_speed_kmh']:.2f} km/hr", 
                   (info_x, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(image, f"Angular: {controller_cmd['angular_speed_degs']:.1f} deg/s", 
                   (info_x, info_y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(image, f"Left Wheel: {controller_cmd['left_wheel_ms']:.3f} m/s", 
                   (info_x, info_y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(image, f"Right Wheel: {controller_cmd['right_wheel_ms']:.3f} m/s", 
                   (info_x, info_y + 75), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(image, f"Action: {controller_cmd['action']} | {controller_cmd['turn_dir']}", 
                   (info_x, info_y + 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(image, f"Rows: {controller_cmd['rows_occupied']:.2f}/6", 
                   (info_x, info_y + 125), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    return image, matched_count, locked_count, obj_count, pose_count