# """
# Robot controller with direct gimbal speed control (NO target angles!)
# """

# import numpy as np
# from config.settings import (
#     ROBOT_MAX_SPEED_MS, ROBOT_MAX_ANGULAR_RAD,
#     Kp_linear, Kp_angular, LINEAR_DEAD_ZONE, ANGULAR_DEAD_ZONE,
#     TARGET_ROWS, SCREEN_ROWS, STOP_ROWS, MIN_ROWS,
#     WHEEL_BASE, WHEEL_GAIN
# )

# class RobotController:
#     """Robot controller with direct gimbal speed control"""
    
#     def __init__(self):
#         # Robot control parameters
#         self.max_speed_ms = ROBOT_MAX_SPEED_MS
#         self.max_angular_rad = ROBOT_MAX_ANGULAR_RAD
#         self.Kp_linear = Kp_linear
#         self.Kp_angular = Kp_angular
#         self.linear_dead_zone = LINEAR_DEAD_ZONE
#         self.angular_dead_zone = ANGULAR_DEAD_ZONE
#         self.target_rows = TARGET_ROWS
#         self.screen_rows = SCREEN_ROWS
#         self.stop_rows = STOP_ROWS
#         self.min_rows = MIN_ROWS
#         self.wheel_base = WHEEL_BASE
#         self.wheel_gain = WHEEL_GAIN
        
#         # Robot smoothing
#         self.prev_linear = 0
#         self.prev_angular = 0
#         self.smoothing_factor = 0.7
        
#         # Gimbal speed control parameters
#         self.max_pan_speed = 45.0    # deg/s (slow and smooth)
#         self.max_tilt_speed = 30.0   # deg/s
        
#         # Gimbal gains - DIRECT SPEED CONTROL
#         self.pan_gain = 0.8    # How aggressively to respond to error
#         self.tilt_gain = 0.6
        
#         # Dead zones - IGNORE small errors
#         self.pan_dead_zone_pixels = 50    # Don't move if error < 50 pixels
#         self.tilt_dead_zone_pixels = 30   # Don't move if error < 30 pixels
        
#         # Smoothing
#         self.gimbal_smoothing = 0.85
#         self.prev_pan_speed = 0
#         self.prev_tilt_speed = 0
        
#         # Tracking state
#         self.consecutive_frames_no_target = 0
        
#     def calculate_rows_occupied(self, bbox, screen_height):
#         """Calculate rows occupied by target"""
#         human_height = bbox[3] - bbox[1]
#         row_height = screen_height / self.screen_rows
#         rows_occupied = human_height / row_height
#         return rows_occupied
    
#     def calculate_horizontal_error(self, bbox, screen_width):
#         """Calculate horizontal error in PIXELS (not normalized)"""
#         human_center_x = (bbox[0] + bbox[2]) / 2
#         screen_center_x = screen_width / 2
#         error_pixels = human_center_x - screen_center_x
#         return error_pixels  # Return raw pixel error!
    
#     def calculate_vertical_error(self, bbox, screen_height):
#         """Calculate vertical error in PIXELS (not normalized)"""
#         human_center_y = (bbox[1] + bbox[3]) / 2
#         screen_center_y = screen_height / 2
#         error_pixels = human_center_y - screen_center_y
#         return error_pixels  # Return raw pixel error!
    
#     def calculate_velocities(self, bbox, screen_width, screen_height):
#         """Calculate linear and angular velocities"""
#         rows_occupied = self.calculate_rows_occupied(bbox, screen_height)

        
#         horizontal_error_norm = self.calculate_horizontal_error(bbox, screen_width) / (screen_width / 2)
#         rows_error = self.target_rows - rows_occupied
        
#         # Linear velocity calculation
#         if abs(rows_error) < self.linear_dead_zone:
#             linear_speed = 0
#         else:
#             linear_speed = self.Kp_linear * rows_error * self.max_speed_ms
#             if rows_occupied >= self.stop_rows:
#                 linear_speed = 0
#             elif rows_occupied <= self.min_rows:
#                 linear_speed = min(self.max_speed_ms * 0.6, abs(linear_speed))
#                 if rows_error > 0:
#                     linear_speed = abs(linear_speed)
        
#         # Angular velocity calculation
#         if abs(horizontal_error_norm) < self.angular_dead_zone:
#             angular_speed = 0
#         else:
#             angular_speed = self.Kp_angular * horizontal_error_norm * self.max_angular_rad
#             if abs(horizontal_error_norm) > 0.3:
#                 angular_speed *= 1.2
        
#         # Clip velocities
#         linear_speed = max(-self.max_speed_ms, min(self.max_speed_ms, linear_speed))
#         angular_speed = max(-self.max_angular_rad, min(self.max_angular_rad, angular_speed))
        
#         # Apply smoothing
#         linear_speed = self.smoothing_factor * linear_speed + (1 - self.smoothing_factor) * self.prev_linear
#         angular_speed = self.smoothing_factor * angular_speed + (1 - self.smoothing_factor) * self.prev_angular
        
#         self.prev_linear = linear_speed
#         self.prev_angular = angular_speed
        
#         return linear_speed, angular_speed, rows_occupied, rows_error, horizontal_error_norm
    
#     def calculate_wheel_speeds(self, linear_speed, angular_speed):
#         """Calculate left and right wheel speeds"""
#         turn_component = self.wheel_gain * (angular_speed * self.wheel_base / 2)
#         left_wheel = linear_speed + turn_component
#         right_wheel = linear_speed - turn_component
#         return left_wheel, right_wheel
    
#     def calculate_gimbal_speeds(self, error_pixels_x, error_pixels_y, screen_width, screen_height):
#         """
#         Calculate gimbal speeds DIRECTLY from pixel errors
        
#         NO target angles! Just speed commands based on error.
#         """
#         # Apply dead zone - don't move if error is small
#         if abs(error_pixels_x) < self.pan_dead_zone_pixels:
#             error_pixels_x = 0
#         if abs(error_pixels_y) < self.tilt_dead_zone_pixels:
#             error_pixels_y = 0
        
#         # Calculate speeds based on error (P-only controller)
#         # Speed = gain * (error / max_error) * max_speed
#         max_error_x = screen_width / 2
#         max_error_y = screen_height / 2
        
#         if max_error_x > 0:
#             pan_speed = self.pan_gain * (error_pixels_x / max_error_x) * self.max_pan_speed
#         else:
#             pan_speed = 0
            
#         if max_error_y > 0:
#             tilt_speed = self.tilt_gain * (error_pixels_y / max_error_y) * self.max_tilt_speed
#         else:
#             tilt_speed = 0
        
#         # Apply smoothing
#         pan_speed = (self.gimbal_smoothing * pan_speed + 
#                     (1 - self.gimbal_smoothing) * self.prev_pan_speed)
#         tilt_speed = (self.gimbal_smoothing * tilt_speed + 
#                      (1 - self.gimbal_smoothing) * self.prev_tilt_speed)
        
#         # Store for next iteration
#         self.prev_pan_speed = pan_speed
#         self.prev_tilt_speed = tilt_speed
        
#         return pan_speed, tilt_speed
    
#     def get_control_command(self, bbox, screen_width, screen_height):
#         """Get complete control command with wheel speeds and gimbal speeds"""
        
#         # Check if target is detected
#         target_detected = bbox is not None and len(bbox) == 4
        
#         if not target_detected:
#             # No target - stop all movement
#             self.consecutive_frames_no_target += 1
            
#             # After 10 frames without target, slowly return to center
#             if self.consecutive_frames_no_target > 10:
#                 pan_speed = -self.prev_pan_speed * 0.5  # Slow return to center
#                 tilt_speed = -self.prev_tilt_speed * 0.5
#             else:
#                 pan_speed = 0
#                 tilt_speed = 0
                
#             left_wheel = 0
#             right_wheel = 0
#             linear_speed = 0
#             angular_speed = 0
#             rows_occupied = 0
#             action = "NO TARGET"
#             turn_dir = "STOPPED"
            
#         else:
#             # Reset counter
#             self.consecutive_frames_no_target = 0
            
#             # Calculate robot velocities
#             linear_speed, angular_speed, rows_occupied, rows_error, horizontal_error_norm = \
#                 self.calculate_velocities(bbox, screen_width, screen_height)
            
#             # Calculate wheel speeds
#             left_wheel, right_wheel = self.calculate_wheel_speeds(linear_speed, angular_speed)
            
#             # Calculate gimbal speeds from pixel errors
#             error_pixels_x = self.calculate_horizontal_error(bbox, screen_width)
#             error_pixels_y = self.calculate_vertical_error(bbox, screen_height)
            
#             pan_speed, tilt_speed = self.calculate_gimbal_speeds(
#                 error_pixels_x, error_pixels_y, screen_width, screen_height
#             )
            
#             # Determine actions
#             if rows_occupied >= self.stop_rows:
#                 action = "EMERGENCY STOP"
#             elif abs(rows_error) < self.linear_dead_zone:
#                 action = "HOLD POSITION"
#             elif rows_error > 0:
#                 action = "MOVE FORWARD"
#             else:
#                 action = "MOVE BACKWARD"
            
#             if abs(horizontal_error_norm) < self.angular_dead_zone:
#                 turn_dir = "STRAIGHT"
#             elif horizontal_error_norm > 0:
#                 turn_dir = "TURN RIGHT"
#             else:
#                 turn_dir = "TURN LEFT"
        
#         return {
#             # Robot commands
#             'linear_speed_ms': linear_speed,
#             'linear_speed_kmh': linear_speed * 3.6,
#             'angular_speed_rad': angular_speed,
#             'angular_speed_degs': np.degrees(angular_speed),
#             'left_wheel_ms': left_wheel,
#             'right_wheel_ms': right_wheel,
#             'action': action,
#             'turn_dir': turn_dir,
#             'rows_occupied': rows_occupied,
#             'horizontal_error': horizontal_error_norm if target_detected else 0,
            
#             # Gimbal commands - DIRECT SPEEDS (NOT ANGLES!)
#             'gimbal_pan_speed': pan_speed,
#             'gimbal_tilt_speed': tilt_speed,
#             'gimbal_error_pixels_x': error_pixels_x if target_detected else 0,
#             'gimbal_error_pixels_y': error_pixels_y if target_detected else 0
#         }
    
#     def reset(self):
#         """Reset all state"""
#         self.prev_linear = 0
#         self.prev_angular = 0
#         self.prev_pan_speed = 0
#         self.prev_tilt_speed = 0
#         self.consecutive_frames_no_target = 0



"""
Robot controller with unified raw pixel error handling
"""

import numpy as np
from config.settings import (
    ROBOT_MAX_SPEED_MS, ROBOT_MAX_ANGULAR_RAD,
    Kp_linear, Kp_angular, LINEAR_DEAD_ZONE, ANGULAR_DEAD_ZONE,
    TARGET_ROWS, SCREEN_ROWS, STOP_ROWS, MIN_ROWS,
    WHEEL_BASE, WHEEL_GAIN
)

class RobotController:
    """Robot controller with unified raw pixel error handling"""
    
    def __init__(self):
        # Robot control parameters
        self.max_speed_ms = ROBOT_MAX_SPEED_MS
        self.max_angular_rad = ROBOT_MAX_ANGULAR_RAD
        self.Kp_linear = Kp_linear
        self.Kp_angular = Kp_angular
        self.linear_dead_zone = LINEAR_DEAD_ZONE
        self.angular_dead_zone_pixels = 16  # 5% of 320px = 16px (UNIFIED!)
        self.target_rows = TARGET_ROWS
        self.screen_rows = SCREEN_ROWS
        self.stop_rows = STOP_ROWS
        self.min_rows = MIN_ROWS
        self.wheel_base = WHEEL_BASE
        self.wheel_gain = WHEEL_GAIN
        
        # Robot smoothing
        self.prev_linear = 0
        self.prev_angular = 0
        self.smoothing_factor = 0.7
        
        # Gimbal speed control parameters
        self.max_pan_speed = 45.0    # deg/s
        self.max_tilt_speed = 30.0   # deg/s
        
        # Gimbal gains
        self.pan_gain = 0.8
        self.tilt_gain = 0.6
        
        # Dead zones in PIXELS (UNIFIED!)
        self.pan_dead_zone_pixels = 50    # Don't move if error < 50 pixels
        self.tilt_dead_zone_pixels = 30   # Don't move if error < 30 pixels
        
        # Smoothing
        self.gimbal_smoothing = 0.85
        self.prev_pan_speed = 0
        self.prev_tilt_speed = 0
        
        # Tracking state
        self.consecutive_frames_no_target = 0
        
    def calculate_rows_occupied(self, bbox, screen_height):
        """Calculate rows occupied by target"""
        human_height = bbox[3] - bbox[1]
        row_height = screen_height / self.screen_rows
        rows_occupied = human_height / row_height
        return rows_occupied
    
    def calculate_horizontal_error_pixels(self, bbox, screen_width):
        """Calculate horizontal error in PIXELS"""
        human_center_x = (bbox[0] + bbox[2]) / 2
        screen_center_x = screen_width / 2
        error_pixels = human_center_x - screen_center_x
        return error_pixels  # Return raw pixel error!
    
    def calculate_vertical_error_pixels(self, bbox, screen_height):
        """Calculate vertical error in PIXELS"""
        human_center_y = (bbox[1] + bbox[3]) / 2
        screen_center_y = screen_height / 2
        error_pixels = human_center_y - screen_center_y
        return error_pixels  # Return raw pixel error!
    
    def calculate_velocities(self, bbox, screen_width, screen_height):
        """Calculate linear and angular velocities using unified raw pixel approach"""
        rows_occupied = self.calculate_rows_occupied(bbox, screen_height)
        
        # Get raw pixel error
        error_pixels_x = self.calculate_horizontal_error_pixels(bbox, screen_width)
        
        # Normalize for angular calculation
        max_error_px = screen_width / 2
        horizontal_error_norm = error_pixels_x / max_error_px
        
        rows_error = self.target_rows - rows_occupied
        
        # Linear velocity calculation (unchanged)
        if abs(rows_error) < self.linear_dead_zone:
            linear_speed = 0
        else:
            linear_speed = self.Kp_linear * rows_error * self.max_speed_ms
            if rows_occupied >= self.stop_rows:
                linear_speed = 0
            elif rows_occupied <= self.min_rows:
                linear_speed = min(self.max_speed_ms * 0.6, abs(linear_speed))
                if rows_error > 0:
                    linear_speed = abs(linear_speed)
        
        # Angular velocity calculation - USING RAW PIXEL DEAD ZONE!
        if abs(error_pixels_x) < self.angular_dead_zone_pixels:  # ← Now in pixels!
            angular_speed = 0
        else:
            angular_speed = self.Kp_angular * horizontal_error_norm * self.max_angular_rad
            if abs(horizontal_error_norm) > 0.3:
                angular_speed *= 1.2
        
        # Clip velocities
        linear_speed = max(-self.max_speed_ms, min(self.max_speed_ms, linear_speed))
        angular_speed = max(-self.max_angular_rad, min(self.max_angular_rad, angular_speed))
        
        # Apply smoothing
        linear_speed = self.smoothing_factor * linear_speed + (1 - self.smoothing_factor) * self.prev_linear
        angular_speed = self.smoothing_factor * angular_speed + (1 - self.smoothing_factor) * self.prev_angular
        
        self.prev_linear = linear_speed
        self.prev_angular = angular_speed
        
        return linear_speed, angular_speed, rows_occupied, rows_error, horizontal_error_norm, error_pixels_x
    
    def calculate_wheel_speeds(self, linear_speed, angular_speed):
        """Calculate left and right wheel speeds"""
        turn_component = self.wheel_gain * (angular_speed * self.wheel_base / 2)
        left_wheel = linear_speed + turn_component
        right_wheel = linear_speed - turn_component
        return left_wheel, right_wheel
    
    def calculate_gimbal_speeds(self, error_pixels_x, error_pixels_y, screen_width, screen_height):
        """Calculate gimbal speeds from raw pixel errors"""
        
        # Apply dead zone in PIXELS
        if abs(error_pixels_x) < self.pan_dead_zone_pixels:
            error_pixels_x = 0
        if abs(error_pixels_y) < self.tilt_dead_zone_pixels:
            error_pixels_y = 0
        
        # Calculate speeds based on error
        max_error_x = screen_width / 2
        max_error_y = screen_height / 2
        
        if max_error_x > 0:
            pan_speed = self.pan_gain * (error_pixels_x / max_error_x) * self.max_pan_speed
        else:
            pan_speed = 0
            
        if max_error_y > 0:
            tilt_speed = self.tilt_gain * (error_pixels_y / max_error_y) * self.max_tilt_speed
        else:
            tilt_speed = 0
        
        # Apply smoothing
        pan_speed = (self.gimbal_smoothing * pan_speed + 
                    (1 - self.gimbal_smoothing) * self.prev_pan_speed)
        tilt_speed = (self.gimbal_smoothing * tilt_speed + 
                     (1 - self.gimbal_smoothing) * self.prev_tilt_speed)
        
        # Store for next iteration
        self.prev_pan_speed = pan_speed
        self.prev_tilt_speed = tilt_speed
        
        return pan_speed, tilt_speed
    
    def get_control_command(self, bbox, screen_width, screen_height):
        """Get complete control command with unified raw pixel errors"""
        
        # Check if target is detected
        target_detected = bbox is not None and len(bbox) == 4
        
        if not target_detected:
            # No target - stop all movement
            self.consecutive_frames_no_target += 1
            
            # After 10 frames without target, slowly return to center
            if self.consecutive_frames_no_target > 10:
                pan_speed = -self.prev_pan_speed * 0.5
                tilt_speed = -self.prev_tilt_speed * 0.5
            else:
                pan_speed = 0
                tilt_speed = 0
                
            left_wheel = 0
            right_wheel = 0
            linear_speed = 0
            angular_speed = 0
            rows_occupied = 0
            action = "NO TARGET"
            turn_dir = "STOPPED"
            error_pixels_x = 0
            error_pixels_y = 0
            horizontal_error_norm = 0
            
        else:
            # Reset counter
            self.consecutive_frames_no_target = 0
            
            # Get raw pixel errors (UNIFIED!)
            error_pixels_x = self.calculate_horizontal_error_pixels(bbox, screen_width)
            error_pixels_y = self.calculate_vertical_error_pixels(bbox, screen_height)
            
            # Calculate robot velocities
            linear_speed, angular_speed, rows_occupied, rows_error, horizontal_error_norm, error_px = \
                self.calculate_velocities(bbox, screen_width, screen_height)
            
            # Calculate wheel speeds
            left_wheel, right_wheel = self.calculate_wheel_speeds(linear_speed, angular_speed)
            
            # Calculate gimbal speeds (using same raw pixel errors!)
            pan_speed, tilt_speed = self.calculate_gimbal_speeds(
                error_pixels_x, error_pixels_y, screen_width, screen_height
            )
            
            # Determine actions
            if rows_occupied >= self.stop_rows:
                action = "EMERGENCY STOP"
            elif abs(rows_error) < self.linear_dead_zone:
                action = "HOLD POSITION"
            elif rows_error > 0:
                action = "MOVE FORWARD"
            else:
                action = "MOVE BACKWARD"
            
            # Use raw pixel error for turn direction (consistent!)
            if abs(error_pixels_x) < self.angular_dead_zone_pixels:
                turn_dir = "STRAIGHT"
            elif error_pixels_x > 0:
                turn_dir = "TURN RIGHT"
            else:
                turn_dir = "TURN LEFT"
        
        return {
            # Robot commands
            'linear_speed_ms': linear_speed,
            'linear_speed_kmh': linear_speed * 3.6,
            'angular_speed_rad': angular_speed,
            'angular_speed_degs': np.degrees(angular_speed),
            'left_wheel_ms': left_wheel,
            'right_wheel_ms': right_wheel,
            'action': action,
            'turn_dir': turn_dir,
            'rows_occupied': rows_occupied,
            'horizontal_error': horizontal_error_norm if target_detected else 0,
            
            # Gimbal commands
            'gimbal_pan_speed': pan_speed,
            'gimbal_tilt_speed': tilt_speed,
            'gimbal_error_pixels_x': error_pixels_x,
            'gimbal_error_pixels_y': error_pixels_y,
            
            # Raw errors (for debugging)
            'error_pixels_x': error_pixels_x,
            'error_pixels_y': error_pixels_y
        }
    
    def reset(self):
        """Reset all state"""
        self.prev_linear = 0
        self.prev_angular = 0
        self.prev_pan_speed = 0
        self.prev_tilt_speed = 0
        self.consecutive_frames_no_target = 0