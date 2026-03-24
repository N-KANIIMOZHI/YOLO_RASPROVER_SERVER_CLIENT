# """
# Main processing pipeline with YOLO11s GPU tracking and frame alternation
# """

# import cv2
# import time
# import numpy as np
# from collections import defaultdict
# from config.settings import (
#     DETECTION_ENABLE, DISPLAY_DETECTION_SCREEN, CONFIDENCE_THRESH, IOU_THRESHOLD,
#     ENABLE_ACTIONS_LOG, ENABLE_INFERENCE_LOG, OBJ_TARGET_CLASSES,
#     TRACK_GRACE_SECONDS, COLOR_LOCK_FRAMES, COLOR_LOCK_THRESHOLD
# )
# from models.loader import load_models
# from control.robot_controller import RobotController
# from detection.torso_detection import calculate_torso_box
# from detection.color_detection import check_torso_color
# from visualization.drawer import draw_tracked_detections


# class Track:
#     """Simple track class for color locking"""
#     def __init__(self, track_id, bbox, frame_time):
#         self.track_id = track_id
#         self.bbox = bbox
#         self.last_seen = frame_time
#         self.torso_bbox = None
#         self.torso_color_matched = False
#         self.color_lock_active = False
#         self.color_lock_frame_count = 0
#         self.color_match_history = []
#         self.hit_count = 1
        
#     def update(self, bbox, frame_time, torso_bbox=None, torso_matched=False):
#         self.bbox = bbox
#         self.last_seen = frame_time
#         self.hit_count += 1
#         if torso_bbox is not None:
#             self.torso_bbox = torso_bbox
#         self.torso_color_matched = torso_matched
        
#         # Update color lock history
#         self.color_match_history.append(torso_matched)
#         if len(self.color_match_history) > COLOR_LOCK_FRAMES:
#             self.color_match_history.pop(0)
        
#         # Check if color lock should activate
#         if not self.color_lock_active:
#             match_count = sum(self.color_match_history)
#             if match_count >= COLOR_LOCK_THRESHOLD:
#                 self.color_lock_active = True
#                 self.color_lock_frame_count = 0
        
#         if self.color_lock_active:
#             self.color_lock_frame_count += 1
    
#     def should_follow(self):
#         return self.color_lock_active or self.torso_color_matched
    
#     def get_follow_priority(self):
#         if self.color_lock_active:
#             return 100
#         elif self.torso_color_matched:
#             return 50
#         return 0
    
#     def is_expired(self, current_time):
#         return (current_time - self.last_seen) > TRACK_GRACE_SECONDS


# class Pipeline:
#     """Main processing pipeline with YOLO tracking and frame alternation"""
    
#     def __init__(self, target_color, inference_logger, actions_logger):
#         self.target_color = target_color
#         self.inference_logger = inference_logger
#         self.actions_logger = actions_logger
        
#         # Load models
#         self.models = load_models()
#         if not self.models:
#             raise RuntimeError("Failed to load models")
        
#         # Initialize components
#         self.controller = RobotController()
        
#         # Track storage
#         self.tracks = {}  # track_id -> Track object
#         self.next_track_id = 1
        
#         # Initialize video capture
#         self.cap = cv2.VideoCapture(0)
#         if not self.cap.isOpened():
#             raise RuntimeError("Could not open webcam")
        
#         self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
#         # Statistics
#         self.fps_counter = 0
#         self.fps_start_time = time.time()
#         self.fps = 0
#         self.frame_count = 0
#         self.obj_counts = defaultdict(int) if DETECTION_ENABLE else None
#         self.pose_counts = {'humans': 0, 'torso': 0, 'matched': 0, 'locked': 0}
#         self.last_report_time = time.time()
#         self.report_number = 1
        
#         # Tracking data
#         self.tracking_data = [None, 0.0, 0.0, 0.0, 0.0]
        
#         # Print configuration
#         self._print_config()
    
#     def _print_config(self):
#         """Print configuration on startup"""
#         print(f"\n=== CONFIGURATION ===")
#         print(f"Object Detection: {'ENABLED' if DETECTION_ENABLE else 'DISABLED'}")
#         print(f"Display Screen: {'ENABLED' if DISPLAY_DETECTION_SCREEN else 'DISABLED'}")
#         print(f"Target Color: {self.target_color.upper()}")
#         print(f"Color Lock: {COLOR_LOCK_THRESHOLD}/{COLOR_LOCK_FRAMES} frames to lock")
#         print()
        
#         # Print frame pattern
#         if DETECTION_ENABLE:
#             print("Frame Pattern: ODD = Object Detection, EVEN = Pose Estimation")
#             print("Object Detection: ENABLED - Processing EVERY frame")
#         else:
#             print("Frame Pattern: EVEN = Pose Estimation, ODD = SKIP")
#             print("Pose Detection: ENABLED - Processing only even frames")
#         print()
        
#         if ENABLE_ACTIONS_LOG and self.actions_logger:
#             self.actions_logger.info("=" * 60)
#             self.actions_logger.info(f"SESSION STARTED - Target Color: {self.target_color}, Detection: {DETECTION_ENABLE}")
#             self.actions_logger.info("=" * 60)
        
#         mode_text = "Pose + Detection" if DETECTION_ENABLE else "Pose Only"
#         print(f"\n=== Starting {mode_text} with YOLO11s GPU Tracking ===")
#         if DISPLAY_DETECTION_SCREEN:
#             print("Press 'q' to quit, 's' to save screenshot, 'p' to print status\n")
#         else:
#             print("Running in headless mode. Press Ctrl+C to stop.\n")

#     def _process_pose_frame(self, frame, current_time):
#         """Process pose estimation frame"""
        
#         # Run YOLO pose tracking
#         results = self.models['pose'].track(
#             frame,
#             persist=True,
#             conf=CONFIDENCE_THRESH,
#             iou=IOU_THRESHOLD,
#             verbose=False
#         )
        
#         return self._process_pose_results(results, frame, current_time)
    
#     def _process_obj_frame(self, frame, current_time):
#         """Process object detection frame"""
        
#         # Run object detection
#         results = self.models['obj'](
#             frame, 
#             conf=CONFIDENCE_THRESH, 
#             iou=IOU_THRESHOLD,
#             verbose=False
#         )
        
#         # Process object detections
#         self._process_object_detections(results)
        
#         # Return current control command based on existing tracks
#         return self._select_target(frame)
    
#     def _process_pose_results(self, results, frame, current_time):
#         """Process YOLO pose tracking results"""
        
#         if results is None or len(results) == 0:
#             return None
        
#         result = results[0]
        
#         if result.boxes is None:
#             return None
        
#         boxes = result.boxes
#         keypoints_data = result.keypoints
        
#         self.pose_counts['humans'] += len(boxes)
        
#         # Get keypoints array - handle YOLO's structure
#         kp_array = None
#         if keypoints_data is not None:
#             if hasattr(keypoints_data, 'data'):
#                 kp_array = keypoints_data.data.cpu().numpy()
#             else:
#                 kp_array = keypoints_data.cpu().numpy()
        
#         for i, box in enumerate(boxes):
#             # Get track ID
#             track_id = int(box.id[0]) if box.id is not None else None
            
#             # Get bounding box
#             x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
#             bbox = [int(x1), int(y1), int(x2), int(y2)]
            
#             # Extract keypoints for this person
#             kp_data = None
#             if kp_array is not None and i < len(kp_array):
#                 kp_data = kp_array[i]  # Shape: (17, 3)
            
#             # Calculate torso box using the 4-point method
#             torso_bbox = None
#             torso_valid = False
            
#             if kp_data is not None:
#                 torso_bbox, torso_valid = calculate_torso_box(kp_data, frame.shape)
                
#                 if torso_bbox is not None:
#                     self.pose_counts['torso'] += 1
            
#             # Check torso color (only if torso is valid)
#             torso_matched = False
#             if torso_valid and torso_bbox is not None:
#                 tx1, ty1, tx2, ty2 = torso_bbox
#                 if tx2 > tx1 and ty2 > ty1:
#                     torso_roi = frame[ty1:ty2, tx1:tx2]
#                     if torso_roi.size > 0:
#                         torso_matched, _ = check_torso_color(frame, torso_bbox, self.target_color)
#                         if torso_matched:
#                             self.pose_counts['matched'] += 1
            
#             # Update or create track
#             if track_id is not None:
#                 if track_id not in self.tracks:
#                     self.tracks[track_id] = Track(track_id, bbox, current_time)
#                 self.tracks[track_id].update(bbox, current_time, torso_bbox, torso_matched)
#             else:
#                 track_id = self.next_track_id
#                 self.next_track_id += 1
#                 self.tracks[track_id] = Track(track_id, bbox, current_time)
#                 self.tracks[track_id].update(bbox, current_time, torso_bbox, torso_matched)
        
#         # Clean up expired tracks
#         self._cleanup_expired_tracks(current_time)
        
#         return self._select_target(frame)
    
#     def _process_object_detections(self, results):
#         """Process object detection results"""
#         if results is None or len(results) == 0:
#             return
        
#         for result in results:
#             if result.boxes is None:
#                 continue
            
#             boxes = result.boxes
#             for box in boxes:
#                 class_id = int(box.cls[0])
#                 if class_id in OBJ_TARGET_CLASSES:
#                     self.obj_counts[OBJ_TARGET_CLASSES[class_id]] += 1
                    
#                     if ENABLE_INFERENCE_LOG and self.inference_logger:
#                         self.inference_logger.info(f"OBJECT: {OBJ_TARGET_CLASSES[class_id]} detected")
    
#     def _select_target(self, frame):
#         """Select best target based on color lock priority"""
#         if not self.tracks:
#             return None
        
#         people_tracks = list(self.tracks.values())
#         people_tracks.sort(key=lambda t: t.get_follow_priority(), reverse=True)
        
#         best_target = people_tracks[0]
        
#         if best_target.should_follow():
#             control_cmd = self.controller.get_control_command(
#                 best_target.bbox, frame.shape[1], frame.shape[0]
#             )
#             control_cmd['best_target'] = best_target
            
#             self.tracking_data = [
#                 best_target.track_id,
#                 control_cmd['linear_speed_kmh'],
#                 control_cmd['angular_speed_degs'],
#                 control_cmd['left_wheel_ms'],
#                 control_cmd['right_wheel_ms']
#             ]
            
#             if best_target.color_lock_active:
#                 self.pose_counts['locked'] += 1
            
#             lock_status = "🔒" if best_target.color_lock_active else "✓" if best_target.torso_color_matched else " "
            
#             print(f"\r[ID:{best_target.track_id:3d}{lock_status}] "
#                   f"Linear: {control_cmd['linear_speed_kmh']:5.2f} km/hr | "
#                   f"Angular: {control_cmd['angular_speed_degs']:6.1f} deg/s | "
#                   f"L:{control_cmd['left_wheel_ms']:6.3f} R:{control_cmd['right_wheel_ms']:6.3f} m/s | "
#                   f"Rows: {control_cmd['rows_occupied']:4.2f}/6 | "
#                   f"{control_cmd['action']:15}", end="")
            
#             if ENABLE_ACTIONS_LOG and self.actions_logger:
#                 self.actions_logger.info(
#                     f"TRACK {best_target.track_id:3d} | "
#                     f"Linear: {control_cmd['linear_speed_kmh']:5.2f} km/hr | "
#                     f"Angular: {control_cmd['angular_speed_degs']:6.1f} deg/s | "
#                     f"L:{control_cmd['left_wheel_ms']:6.3f} R:{control_cmd['right_wheel_ms']:6.3f} m/s | "
#                     f"Action: {control_cmd['action']} | Locked: {best_target.color_lock_active}"
#                 )
            
#             return control_cmd
        
#         return None
    
#     def _cleanup_expired_tracks(self, current_time):
#         """Remove expired tracks"""
#         expired = [tid for tid, track in self.tracks.items() if track.is_expired(current_time)]
#         for tid in expired:
#             del self.tracks[tid]
    
#     def _display_frame(self, frame, control_cmd, is_even_frame):
#         """Display frame with visualizations"""
#         tracks_list = list(self.tracks.values())
        
#         if DETECTION_ENABLE:
#             mode_text = "POSE" if is_even_frame else "OBJECT"
#         else:
#             mode_text = "POSE" if is_even_frame else "SKIP"
        
#         frame, matched, locked, obj_count, pose_count = draw_tracked_detections(
#             frame, tracks_list, self.target_color, control_cmd
#         )
        
#         detection_status = "ON" if DETECTION_ENABLE else "OFF"
#         cv2.putText(frame, f"FPS: {self.fps} | Detection: {detection_status}", (10, 30),
#                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
#         cv2.putText(frame, f"Tracks: {len(self.tracks)} | Matched:{matched} Locked:{locked}", 
#                    (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#         cv2.putText(frame, f"Mode: {mode_text} | Frame: {self.frame_count}", (10, 90),
#                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
#         if self.tracking_data[0] is not None:
#             track_display = f"ID:{self.tracking_data[0]} L:{self.tracking_data[1]:.2f}km/h A:{self.tracking_data[2]:.1f}deg/s"
#             cv2.putText(frame, track_display, (10, 120),
#                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            
#             wheel_display = f"L:{self.tracking_data[3]:.3f} R:{self.tracking_data[4]:.3f} m/s"
#             cv2.putText(frame, wheel_display, (10, 150),
#                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 0), 1)
        
#         cv2.imshow('YOLO11s GPU Tracking', frame)
        
#         key = cv2.waitKey(1) & 0xFF
#         if key == ord('q'):
#             raise KeyboardInterrupt
#         elif key == ord('s'):
#             self._save_screenshot(frame)
#         elif key == ord('p'):
#             self._print_status()
    
#     def _save_screenshot(self, frame):
#         """Save screenshot"""
#         timestamp = int(time.time())
#         filename = f"tracked_{timestamp}.jpg"
#         cv2.imwrite(filename, frame)
#         print(f"\nScreenshot saved: {filename}")
#         if ENABLE_ACTIONS_LOG and self.actions_logger:
#             self.actions_logger.info(f"SCREENSHOT: {filename}")
    
#     def _print_status(self):
#         """Print current status"""
#         print(f"\n\n=== Status ===")
#         print(f"Tracking Data: ID={self.tracking_data[0]}, "
#               f"Linear={self.tracking_data[1]:.2f} km/hr, "
#               f"Angular={self.tracking_data[2]:.1f} deg/s")
#         print(f"Wheel Speeds: L={self.tracking_data[3]:.3f} m/s, R={self.tracking_data[4]:.3f} m/s")
#         print(f"Active IDs: {sorted(self.tracks.keys())}")
#         if self.obj_counts:
#             print(f"Object Counts: {dict(self.obj_counts)}")
#         print("=" * 40)
    
#     def _print_report(self):
#         """Print 30-second report"""
#         processed_frames = self.frame_count if DETECTION_ENABLE else (self.frame_count // 2)
#         print(f"\n\n=== 30-Second Report #{self.report_number} ===")
#         print(f"Frames: {self.frame_count} | Processed: {processed_frames} | FPS: {self.fps:.1f}")
#         print(f"Active Tracks: {len(self.tracks)}")
#         print(f"Active IDs: {sorted(self.tracks.keys()) if self.tracks else 'None'}")
        
#         if DETECTION_ENABLE and self.obj_counts:
#             print(f"Objects - Chair: {self.obj_counts.get('chair', 0)}, "
#                   f"Bottle: {self.obj_counts.get('bottle', 0)}, "
#                   f"Cellphone: {self.obj_counts.get('cellphone', 0)}")
        
#         print(f"Pose - Humans: {self.pose_counts['humans']}, Torso: {self.pose_counts['torso']}")
#         print(f"Color Matched: {self.pose_counts['matched']}, Locked: {self.pose_counts['locked']}")
#         print("=" * 50)
        
#         if ENABLE_ACTIONS_LOG and self.actions_logger:
#             self.actions_logger.info(f"=== 30-Second Report #{self.report_number} ===")
#             self.actions_logger.info(f"Frames: {self.frame_count} | Processed: {processed_frames} | FPS: {self.fps:.1f}")
#             self.actions_logger.info(f"Active Tracks: {len(self.tracks)}")
#             self.actions_logger.info(f"Active IDs: {sorted(self.tracks.keys()) if self.tracks else 'None'}")
    
#     def cleanup(self):
#         """Cleanup resources"""
#         processed_frames = self.frame_count if DETECTION_ENABLE else (self.frame_count // 2)
#         print(f"\n\n=== Final Statistics ===")
#         print(f"Total frames: {self.frame_count}")
#         print(f"Processed frames: {processed_frames}")
#         print(f"Average FPS: {self.frame_count / ((time.time() - self.fps_start_time + self.frame_count/self.fps) if self.fps > 0 else 1):.1f}")
#         print(f"Detection was: {'ENABLED' if DETECTION_ENABLE else 'DISABLED'}")
        
#         if ENABLE_ACTIONS_LOG and self.actions_logger:
#             self.actions_logger.info("=" * 60)
#             self.actions_logger.info(f"SESSION ENDED - Total frames: {self.frame_count}, Processed: {processed_frames}")
#             self.actions_logger.info("=" * 60)
        
#         self.cap.release()
#         if DISPLAY_DETECTION_SCREEN:
#             cv2.destroyAllWindows()


    
#     def run(self):
#         """Main processing loop"""
#         try:
#             while True:
#                 ret, frame = self.cap.read()
#                 if not ret:
#                     break
                
#                 self.frame_count += 1
#                 current_time = time.time()
                
#                 # Determine frame type based on frame count
#                 is_even_frame = (self.frame_count % 2 == 0)
                
#                 if DETECTION_ENABLE:
#                     # When detection is enabled: process EVERY frame
#                     # ODD frames = Object Detection, EVEN frames = Pose Estimation
#                     process_this_frame = True
#                     use_pose = is_even_frame
#                 else:
#                     # When detection is disabled: only process even frames for pose
#                     process_this_frame = is_even_frame
#                     use_pose = True
                
#                 # Process frame based on type
#                 if process_this_frame:
#                     if use_pose:
#                         # Process POSE frame
#                         control_cmd = self._process_pose_frame(frame, current_time)
#                         if ENABLE_INFERENCE_LOG and self.inference_logger:
#                             self.inference_logger.info(f"Frame {self.frame_count:4d} (POSE  ): Pose Inference")
#                     else:
#                         # Process OBJECT DETECTION frame
#                         control_cmd = self._process_obj_frame(frame, current_time)
#                         if ENABLE_INFERENCE_LOG and self.inference_logger:
#                             self.inference_logger.info(f"Frame {self.frame_count:4d} (OBJECT): Object Inference")
#                 else:
#                     # SKIP frame
#                     control_cmd = None
#                     if ENABLE_INFERENCE_LOG and self.inference_logger:
#                         self.inference_logger.info(f"Frame {self.frame_count:4d} (SKIP  ): No inference")
                
#                 # Display if enabled
#                 if DISPLAY_DETECTION_SCREEN:
#                     self._display_frame(frame, control_cmd, is_even_frame)
                
#                 # Update FPS
#                 self.fps_counter += 1
#                 if time.time() - self.fps_start_time >= 1.0:
#                     self.fps = self.fps_counter
#                     self.fps_counter = 0
#                     self.fps_start_time = time.time()
                
#                 # Periodic reporting
#                 if current_time - self.last_report_time >= 30.0:
#                     self._print_report()
#                     self.last_report_time = current_time
#                     self.report_number += 1
#                     self.pose_counts = {'humans': 0, 'torso': 0, 'matched': 0, 'locked': 0}
#                     if self.obj_counts:
#                         self.obj_counts.clear()
        
#         except KeyboardInterrupt:
#             print("\n\nInterrupted by user")



"""
Main processing pipeline with YOLO11s GPU tracking and frame alternation
"""

import cv2
import time
import numpy as np
from collections import defaultdict
from config.settings import (
    DETECTION_ENABLE, DISPLAY_DETECTION_SCREEN, CONFIDENCE_THRESH, IOU_THRESHOLD,
    ENABLE_ACTIONS_LOG, ENABLE_INFERENCE_LOG, OBJ_TARGET_CLASSES,
    TRACK_GRACE_SECONDS, COLOR_LOCK_FRAMES, COLOR_LOCK_THRESHOLD
)
from models.loader import load_models
from control.robot_controller import RobotController
from detection.torso_detection import calculate_torso_box
from detection.color_detection import check_torso_color
from visualization.drawer import draw_tracked_detections


class Track:
    """Simple track class for color locking"""
    def __init__(self, track_id, bbox, frame_time):
        self.track_id = track_id
        self.bbox = bbox
        self.last_seen = frame_time
        self.torso_bbox = None
        self.torso_color_matched = False
        self.color_lock_active = False
        self.color_lock_frame_count = 0
        self.color_match_history = []
        self.hit_count = 1
        
    def update(self, bbox, frame_time, torso_bbox=None, torso_matched=False):
        self.bbox = bbox
        self.last_seen = frame_time
        self.hit_count += 1
        if torso_bbox is not None:
            self.torso_bbox = torso_bbox
        self.torso_color_matched = torso_matched
        
        # Update color lock history
        self.color_match_history.append(torso_matched)
        if len(self.color_match_history) > COLOR_LOCK_FRAMES:
            self.color_match_history.pop(0)
        
        # Check if color lock should activate
        if not self.color_lock_active:
            match_count = sum(self.color_match_history)
            if match_count >= COLOR_LOCK_THRESHOLD:
                self.color_lock_active = True
                self.color_lock_frame_count = 0
        
        if self.color_lock_active:
            self.color_lock_frame_count += 1
    
    def should_follow(self):
        return self.color_lock_active or self.torso_color_matched
    
    def get_follow_priority(self):
        if self.color_lock_active:
            return 100
        elif self.torso_color_matched:
            return 50
        return 0
    
    def is_expired(self, current_time):
        return (current_time - self.last_seen) > TRACK_GRACE_SECONDS


class Pipeline:
    """Main processing pipeline with YOLO tracking and frame alternation"""
    
    def __init__(self, target_color, inference_logger, actions_logger, 
                 frame_getter=None, processed_frame_callback=None, 
                 control_cmd_callback=None):
        self.target_color = target_color
        self.inference_logger = inference_logger
        self.actions_logger = actions_logger
        
        # Function to get current frame and callbacks
        self.get_frame = frame_getter
        self.processed_frame_callback = processed_frame_callback
        self.control_cmd_callback = control_cmd_callback
        
        # Load models
        self.models = load_models()
        if not self.models:
            raise RuntimeError("Failed to load models")
        
        # Initialize components
        self.controller = RobotController()
        
        # Track storage
        self.tracks = {}  # track_id -> Track object
        self.next_track_id = 1
        
        # FPS Tracking
        self.frame_count = 0
        self.processed_count = 0  # Count of actually processed frames (not skipped)
        self.fps_start_time = time.time()
        self.current_fps = 0  # Current instantaneous FPS
        self.fps_counter = 0
        self.fps_update_time = time.time()
        
        # 30-second average FPS tracking
        self.fps_history = []  # Store FPS values every second
        self.avg_fps = 0
        self.avg_fps_start_time = time.time()
        self.avg_fps_counter = 0
        self.avg_fps_sum = 0
        
        # Statistics
        self.obj_counts = defaultdict(int) if DETECTION_ENABLE else None
        self.pose_counts = {'humans': 0, 'torso': 0, 'matched': 0, 'locked': 0}
        self.last_report_time = time.time()
        self.report_number = 1
        
        # Tracking data
        self.tracking_data = [None, 0.0, 0.0, 0.0, 0.0]
        
        # Latest control command for callbacks
        self.latest_control_cmd = None
        
        # Print configuration
        self._print_config()
    
    def _print_config(self):
        """Print configuration on startup"""
        print(f"\n=== CONFIGURATION ===")
        print(f"Object Detection: {'ENABLED' if DETECTION_ENABLE else 'DISABLED'}")
        print(f"Display Screen: {'ENABLED' if DISPLAY_DETECTION_SCREEN else 'DISABLED'}")
        print(f"Target Color: {self.target_color.upper()}")
        print(f"Color Lock: {COLOR_LOCK_THRESHOLD}/{COLOR_LOCK_FRAMES} frames to lock")
        print()
        
        # Print frame pattern
        if DETECTION_ENABLE:
            print("Frame Pattern: ODD = Object Detection, EVEN = Pose Estimation")
            print("Object Detection: ENABLED - Processing EVERY frame")
        else:
            print("Frame Pattern: EVEN = Pose Estimation, ODD = SKIP")
            print("Pose Detection: ENABLED - Processing only even frames")
        print()
        
        if ENABLE_ACTIONS_LOG and self.actions_logger:
            self.actions_logger.info("=" * 60)
            self.actions_logger.info(f"SESSION STARTED - Target Color: {self.target_color}, Detection: {DETECTION_ENABLE}")
            self.actions_logger.info("=" * 60)
        
        mode_text = "Pose + Detection" if DETECTION_ENABLE else "Pose Only"
        print(f"\n=== Starting {mode_text} with YOLO11s GPU Tracking ===")
        print("🌐 Stream available at: http://192.168.15.107:5000")
        print("🤖 Wheel commands sent back to Raspberry Pi in /upload response")
        print("Press Ctrl+C to stop.\n")

    def _process_pose_frame(self, frame, current_time):
        """Process pose estimation frame"""
        start_time = time.time()
        
        # Run YOLO pose tracking
        results = self.models['pose'].track(
            frame,
            persist=True,
            conf=CONFIDENCE_THRESH,
            iou=IOU_THRESHOLD,
            verbose=False
        )
        
        inference_time = (time.time() - start_time) * 1000  # Convert to ms
        
        if ENABLE_INFERENCE_LOG and self.inference_logger:
            self.inference_logger.info(f"POSE Inference: {inference_time:.1f}ms")
        
        return self._process_pose_results(results, frame, current_time)
    
    def _process_obj_frame(self, frame, current_time):
        """Process object detection frame"""
        start_time = time.time()
        
        # Run object detection
        results = self.models['obj'](
            frame, 
            conf=CONFIDENCE_THRESH, 
            iou=IOU_THRESHOLD,
            verbose=False
        )
        
        inference_time = (time.time() - start_time) * 1000  # Convert to ms
        
        if ENABLE_INFERENCE_LOG and self.inference_logger:
            self.inference_logger.info(f"OBJECT Inference: {inference_time:.1f}ms")
        
        # Process object detections
        self._process_object_detections(results)
        
        # Return current control command based on existing tracks
        return self._select_target(frame)
    
    def _process_pose_results(self, results, frame, current_time):
        """Process YOLO pose tracking results"""
        
        if results is None or len(results) == 0:
            return None
        
        result = results[0]
        
        if result.boxes is None:
            return None
        
        boxes = result.boxes
        keypoints_data = result.keypoints
        
        self.pose_counts['humans'] += len(boxes)
        
        # Get keypoints array - handle YOLO's structure
        kp_array = None
        if keypoints_data is not None:
            if hasattr(keypoints_data, 'data'):
                kp_array = keypoints_data.data.cpu().numpy()
            else:
                kp_array = keypoints_data.cpu().numpy()
        
        for i, box in enumerate(boxes):
            # Get track ID
            track_id = int(box.id[0]) if box.id is not None else None
            
            # Get bounding box
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            bbox = [int(x1), int(y1), int(x2), int(y2)]
            
            # Extract keypoints for this person
            kp_data = None
            if kp_array is not None and i < len(kp_array):
                kp_data = kp_array[i]  # Shape: (17, 3)
            
            # Calculate torso box using the 4-point method
            torso_bbox = None
            torso_valid = False
            
            if kp_data is not None:
                torso_bbox, torso_valid = calculate_torso_box(kp_data, frame.shape)
                
                if torso_bbox is not None:
                    self.pose_counts['torso'] += 1
            
            # Check torso color (only if torso is valid)
            torso_matched = False
            if torso_valid and torso_bbox is not None:
                tx1, ty1, tx2, ty2 = torso_bbox
                if tx2 > tx1 and ty2 > ty1:
                    torso_roi = frame[ty1:ty2, tx1:tx2]
                    if torso_roi.size > 0:
                        torso_matched, _ = check_torso_color(frame, torso_bbox, self.target_color)
                        if torso_matched:
                            self.pose_counts['matched'] += 1
            
            # Update or create track
            if track_id is not None:
                if track_id not in self.tracks:
                    self.tracks[track_id] = Track(track_id, bbox, current_time)
                self.tracks[track_id].update(bbox, current_time, torso_bbox, torso_matched)
            else:
                track_id = self.next_track_id
                self.next_track_id += 1
                self.tracks[track_id] = Track(track_id, bbox, current_time)
                self.tracks[track_id].update(bbox, current_time, torso_bbox, torso_matched)
        
        # Clean up expired tracks
        self._cleanup_expired_tracks(current_time)
        
        return self._select_target(frame)
    
    def _process_object_detections(self, results):
        """Process object detection results"""
        if results is None or len(results) == 0:
            return
        
        for result in results:
            if result.boxes is None:
                continue
            
            boxes = result.boxes
            for box in boxes:
                class_id = int(box.cls[0])
                if class_id in OBJ_TARGET_CLASSES:
                    self.obj_counts[OBJ_TARGET_CLASSES[class_id]] += 1
                    
                    if ENABLE_INFERENCE_LOG and self.inference_logger:
                        self.inference_logger.info(f"OBJECT: {OBJ_TARGET_CLASSES[class_id]} detected")
    
    def _select_target(self, frame):
        """Select best target based on color lock priority"""
        if not self.tracks:
            return None
        
        people_tracks = list(self.tracks.values())
        people_tracks.sort(key=lambda t: t.get_follow_priority(), reverse=True)
        
        best_target = people_tracks[0]
        
        if best_target.should_follow():
            control_cmd = self.controller.get_control_command(
                best_target.bbox, frame.shape[1], frame.shape[0]
            )
            control_cmd['best_target'] = best_target
            
            self.tracking_data = [
                best_target.track_id,
                control_cmd['linear_speed_kmh'],
                control_cmd['angular_speed_degs'],
                control_cmd['left_wheel_ms'],
                control_cmd['right_wheel_ms']
            ]
            
            if best_target.color_lock_active:
                self.pose_counts['locked'] += 1
            
            lock_status = "🔒" if best_target.color_lock_active else "✓" if best_target.torso_color_matched else " "
            
            print(f"\r[ID:{best_target.track_id:3d}{lock_status}] "
                  f"Linear: {control_cmd['linear_speed_kmh']:5.2f} km/hr | "
                  f"Angular: {control_cmd['angular_speed_degs']:6.1f} deg/s | "
                  f"L:{control_cmd['left_wheel_ms']:6.3f} R:{control_cmd['right_wheel_ms']:6.3f} m/s | "
                  f"Rows: {control_cmd['rows_occupied']:4.2f}/6 | "
                  f"{control_cmd['action']:15} | FPS:{self.current_fps:3.1f} Avg:{self.avg_fps:3.1f}", end="")
            
            if ENABLE_ACTIONS_LOG and self.actions_logger:
                self.actions_logger.info(
                    f"TRACK {best_target.track_id:3d} | "
                    f"Linear: {control_cmd['linear_speed_kmh']:5.2f} km/hr | "
                    f"Angular: {control_cmd['angular_speed_degs']:6.1f} deg/s | "
                    f"L:{control_cmd['left_wheel_ms']:6.3f} R:{control_cmd['right_wheel_ms']:6.3f} m/s | "
                    f"Action: {control_cmd['action']} | Locked: {best_target.color_lock_active} | "
                    f"FPS: {self.current_fps:.1f} | Avg FPS: {self.avg_fps:.1f}"
                )
            
            # Call the control command callback if provided
            if self.control_cmd_callback:
                self.control_cmd_callback(control_cmd)
            
            return control_cmd
        
        return None
    
    def _cleanup_expired_tracks(self, current_time):
        """Remove expired tracks"""
        expired = [tid for tid, track in self.tracks.items() if track.is_expired(current_time)]
        for tid in expired:
            del self.tracks[tid]
    
    def _update_fps(self):
        """Update current FPS and calculate 30-second average"""
        current_time = time.time()
        
        # Update current FPS every second
        if current_time - self.fps_update_time >= 1.0:
            self.current_fps = self.fps_counter
            self.fps_counter = 0
            self.fps_update_time = current_time
            
            # Store FPS value for average calculation
            self.fps_history.append(self.current_fps)
            
            # Keep only last 30 seconds of FPS data (30 values if updated every second)
            if len(self.fps_history) > 30:
                self.fps_history.pop(0)
            
            # Calculate average FPS over last 30 seconds
            if self.fps_history:
                self.avg_fps = sum(self.fps_history) / len(self.fps_history)
    
    def _draw_and_send_frame(self, frame, control_cmd, is_even_frame):
        """Draw visualizations on frame and send to web interface"""
        tracks_list = list(self.tracks.values())
        
        if DETECTION_ENABLE:
            mode_text = "POSE" if is_even_frame else "OBJECT"
        else:
            mode_text = "POSE" if is_even_frame else "SKIP"
        
        # Draw all visualizations on the frame
        frame, matched, locked, obj_count, pose_count = draw_tracked_detections(
            frame, tracks_list, self.target_color, control_cmd
        )
        
        # Add text overlays with FPS info
        detection_status = "ON" if DETECTION_ENABLE else "OFF"
        
        # Line 1: FPS and detection status
        cv2.putText(frame, f"FPS: {self.current_fps:.1f} (Avg 30s: {self.avg_fps:.1f}) | Detection: {detection_status}", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Line 2: Track info
        cv2.putText(frame, f"Tracks: {len(self.tracks)} | Matched:{matched} Locked:{locked} | Processed: {self.processed_count}", 
                   (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)
        
        # Line 3: Mode and frame info
        cv2.putText(frame, f"Mode: {mode_text} | Frame: {self.frame_count}", 
                   (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)
        
        # Line 4: Tracking data if available
        if self.tracking_data[0] is not None:
            track_display = f"ID:{self.tracking_data[0]} L:{self.tracking_data[1]:.2f}km/h A:{self.tracking_data[2]:.1f}deg/s"
            cv2.putText(frame, track_display, (10, 105),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 2)
            
            wheel_display = f"L:{self.tracking_data[3]:.3f} R:{self.tracking_data[4]:.3f} m/s"
            cv2.putText(frame, wheel_display, (10, 130),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 0), 1)
        
        # Send processed frame to web interface via callback
        if self.processed_frame_callback:
            self.processed_frame_callback(frame)
        
        # Also show OpenCV window if enabled
        if DISPLAY_DETECTION_SCREEN:
            cv2.imshow('YOLO11s GPU Tracking', frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                raise KeyboardInterrupt
            elif key == ord('s'):
                self._save_screenshot(frame)
            elif key == ord('p'):
                self._print_status()
    
    def _save_screenshot(self, frame):
        """Save screenshot"""
        timestamp = int(time.time())
        filename = f"tracked_{timestamp}.jpg"
        cv2.imwrite(filename, frame)
        print(f"\nScreenshot saved: {filename}")
        if ENABLE_ACTIONS_LOG and self.actions_logger:
            self.actions_logger.info(f"SCREENSHOT: {filename}")
    
    def _print_status(self):
        """Print current status"""
        print(f"\n\n=== Status ===")
        print(f"Tracking Data: ID={self.tracking_data[0]}, "
              f"Linear={self.tracking_data[1]:.2f} km/hr, "
              f"Angular={self.tracking_data[2]:.1f} deg/s")
        print(f"Wheel Speeds: L={self.tracking_data[3]:.3f} m/s, R={self.tracking_data[4]:.3f} m/s")
        print(f"Active IDs: {sorted(self.tracks.keys())}")
        print(f"FPS: Current={self.current_fps:.1f} | 30s Avg={self.avg_fps:.1f}")
        print(f"Total Frames: {self.frame_count} | Processed: {self.processed_count}")
        if self.obj_counts:
            print(f"Object Counts: {dict(self.obj_counts)}")
        print("=" * 40)
    
    def _print_report(self):
        """Print 30-second report with average FPS"""
        elapsed = time.time() - self.avg_fps_start_time
        
        print(f"\n\n{'='*60}")
        print(f"📊 30-Second Performance Report #{self.report_number}")
        print(f"{'='*60}")
        print(f"⏱️  Time Period: {elapsed:.1f} seconds")
        print(f"📹 Total Frames Received: {self.frame_count}")
        print(f"⚙️  Processed Frames: {self.processed_count}")
        print(f"📈 Processing Rate: {self.processed_count/elapsed:.1f} frames/sec")
        print(f"🎯 Average FPS (30s): {self.avg_fps:.2f}")
        print(f"⚡ Current FPS: {self.current_fps:.2f}")
        print(f"\n👥 Tracking Statistics:")
        print(f"   • Active Tracks: {len(self.tracks)}")
        print(f"   • Active IDs: {sorted(self.tracks.keys()) if self.tracks else 'None'}")
        
        if DETECTION_ENABLE and self.obj_counts:
            print(f"\n📦 Object Detection Counts (30s):")
            print(f"   • Chair: {self.obj_counts.get('chair', 0)}")
            print(f"   • Bottle: {self.obj_counts.get('bottle', 0)}")
            print(f"   • Cellphone: {self.obj_counts.get('cellphone', 0)}")
        
        print(f"\n🧍 Pose Estimation Statistics (30s):")
        print(f"   • Humans Detected: {self.pose_counts['humans']}")
        print(f"   • Torso Boxes: {self.pose_counts['torso']}")
        print(f"   • Color Matched: {self.pose_counts['matched']}")
        print(f"   • Color Locked: {self.pose_counts['locked']}")
        
        print(f"\n💾 Performance Summary:")
        print(f"   • FPS Range: {min(self.fps_history) if self.fps_history else 0:.1f} - {max(self.fps_history) if self.fps_history else 0:.1f}")
        print(f"   • FPS Std Dev: {np.std(self.fps_history) if len(self.fps_history) > 1 else 0:.2f}")
        print(f"{'='*60}\n")
        
        if ENABLE_ACTIONS_LOG and self.actions_logger:
            self.actions_logger.info(f"=== 30-Second Report #{self.report_number} ===")
            self.actions_logger.info(f"Time: {elapsed:.1f}s | Frames: {self.frame_count} | Processed: {self.processed_count}")
            self.actions_logger.info(f"Avg FPS: {self.avg_fps:.2f} | Current FPS: {self.current_fps:.2f}")
            self.actions_logger.info(f"Active Tracks: {len(self.tracks)}")
            self.actions_logger.info(f"Humans: {self.pose_counts['humans']} | Matched: {self.pose_counts['matched']} | Locked: {self.pose_counts['locked']}")
    
    def cleanup(self):
        """Cleanup resources"""
        total_time = time.time() - self.fps_start_time
        overall_avg_fps = self.processed_count / total_time if total_time > 0 else 0
        
        print(f"\n\n{'='*60}")
        print(f"📊 FINAL STATISTICS")
        print(f"{'='*60}")
        print(f"⏱️  Total Runtime: {total_time:.1f} seconds")
        print(f"📹 Total Frames Received: {self.frame_count}")
        print(f"⚙️  Total Processed Frames: {self.processed_count}")
        print(f"📈 Overall Processing Rate: {overall_avg_fps:.2f} frames/sec")
        print(f"🎯 Average FPS (last 30s): {self.avg_fps:.2f}")
        print(f"⚡ Peak FPS: {max(self.fps_history) if self.fps_history else 0:.2f}")
        print(f"🐌 Min FPS: {min(self.fps_history) if self.fps_history else 0:.2f}")
        print(f"🎨 Target Color: {self.target_color.upper()}")
        print(f"🔍 Detection Mode: {'ENABLED' if DETECTION_ENABLE else 'DISABLED'}")
        print(f"{'='*60}\n")
        
        if ENABLE_ACTIONS_LOG and self.actions_logger:
            self.actions_logger.info("=" * 60)
            self.actions_logger.info(f"SESSION ENDED - Total frames: {self.frame_count}, Processed: {self.processed_count}")
            self.actions_logger.info(f"Overall FPS: {overall_avg_fps:.2f}")
            self.actions_logger.info("=" * 60)
        
        if DISPLAY_DETECTION_SCREEN:
            cv2.destroyAllWindows()
    
    def run(self):
        """Main processing loop"""
        try:
            while True:
                # Get frame from the function provided by main.py
                if self.get_frame is None:
                    print("Error: No frame getter function set!")
                    break
                
                frame = self.get_frame()
                
                if frame is None:
                    # No frame available yet, wait
                    time.sleep(0.001)
                    continue
                
                # Increment frame counter
                self.frame_count += 1
                current_time = time.time()
                
                # Determine frame type based on frame count
                is_even_frame = (self.frame_count % 2 == 0)
                
                if DETECTION_ENABLE:
                    # When detection is enabled: process EVERY frame
                    # ODD frames = Object Detection, EVEN frames = Pose Estimation
                    process_this_frame = True
                    use_pose = is_even_frame
                else:
                    # When detection is disabled: only process even frames for pose
                    process_this_frame = is_even_frame
                    use_pose = True
                
                # Process frame based on type
                if process_this_frame:
                    self.processed_count += 1
                    
                    if use_pose:
                        # Process POSE frame
                        control_cmd = self._process_pose_frame(frame, current_time)
                        if ENABLE_INFERENCE_LOG and self.inference_logger:
                            self.inference_logger.info(f"Frame {self.frame_count:4d} (POSE  ): Pose Inference")
                    else:
                        # Process OBJECT DETECTION frame
                        control_cmd = self._process_obj_frame(frame, current_time)
                        if ENABLE_INFERENCE_LOG and self.inference_logger:
                            self.inference_logger.info(f"Frame {self.frame_count:4d} (OBJECT): Object Inference")
                    
                    # Increment FPS counter for processed frames
                    self.fps_counter += 1
                else:
                    # SKIP frame - no processing
                    control_cmd = None
                    if ENABLE_INFERENCE_LOG and self.inference_logger:
                        self.inference_logger.info(f"Frame {self.frame_count:4d} (SKIP  ): No inference")
                
                # Update FPS calculations
                self._update_fps()
                
                # Draw visualizations and send to web (always draw, even on skipped frames)
                # This ensures the web stream shows the latest frame with overlays
                self._draw_and_send_frame(frame, control_cmd, is_even_frame)
                
                # Periodic reporting every 30 seconds
                if current_time - self.last_report_time >= 30.0:
                    self._print_report()
                    self.last_report_time = current_time
                    self.report_number += 1
                    
                    # Reset statistics for next 30-second period
                    self.pose_counts = {'humans': 0, 'torso': 0, 'matched': 0, 'locked': 0}
                    if self.obj_counts:
                        self.obj_counts.clear()
        
        except KeyboardInterrupt:
            print("\n\nInterrupted by user")
        finally:
            self.cleanup()