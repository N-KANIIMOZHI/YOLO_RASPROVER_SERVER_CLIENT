"""
Robot controller for velocity calculation with wheel speeds
"""

import numpy as np
from config.settings import (
    ROBOT_MAX_SPEED_MS, ROBOT_MAX_ANGULAR_RAD,
    Kp_linear, Kp_angular, LINEAR_DEAD_ZONE, ANGULAR_DEAD_ZONE,
    TARGET_ROWS, SCREEN_ROWS, STOP_ROWS, MIN_ROWS,
    WHEEL_BASE, WHEEL_GAIN
)

class RobotController:
    """Robot controller for calculating velocities based on target position"""
    
    def __init__(self):
        self.max_speed_ms = ROBOT_MAX_SPEED_MS
        self.max_angular_rad = ROBOT_MAX_ANGULAR_RAD
        self.Kp_linear = Kp_linear
        self.Kp_angular = Kp_angular
        self.linear_dead_zone = LINEAR_DEAD_ZONE
        self.angular_dead_zone = ANGULAR_DEAD_ZONE
        self.target_rows = TARGET_ROWS
        self.screen_rows = SCREEN_ROWS
        self.stop_rows = STOP_ROWS
        self.min_rows = MIN_ROWS
        self.wheel_base = WHEEL_BASE
        self.wheel_gain = WHEEL_GAIN
        
        self.prev_linear = 0
        self.prev_angular = 0
        self.smoothing_factor = 0.7
        
    def calculate_rows_occupied(self, bbox, screen_height):
        """Calculate rows occupied by target"""
        human_height = bbox[3] - bbox[1]
        row_height = screen_height / self.screen_rows
        rows_occupied = human_height / row_height
        return rows_occupied
    
    def calculate_horizontal_error(self, bbox, screen_width):
        """Calculate horizontal error from screen center"""
        human_center_x = (bbox[0] + bbox[2]) / 2
        screen_center_x = screen_width / 2
        error = human_center_x - screen_center_x
        normalized_error = error / (screen_width / 2)
        return max(-1.0, min(1.0, normalized_error))
    
    def calculate_velocities(self, bbox, screen_width, screen_height):
        """Calculate linear and angular velocities"""
        rows_occupied = self.calculate_rows_occupied(bbox, screen_height)
        horizontal_error = self.calculate_horizontal_error(bbox, screen_width)
        rows_error = self.target_rows - rows_occupied
        
        # Linear velocity calculation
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
        
        # Angular velocity calculation
        if abs(horizontal_error) < self.angular_dead_zone:
            angular_speed = 0
        else:
            angular_speed = self.Kp_angular * horizontal_error * self.max_angular_rad
            if abs(horizontal_error) > 0.3:
                angular_speed *= 1.2
        
        # Clip velocities
        linear_speed = max(-self.max_speed_ms, min(self.max_speed_ms, linear_speed))
        angular_speed = max(-self.max_angular_rad, min(self.max_angular_rad, angular_speed))
        
        # Apply smoothing
        linear_speed = self.smoothing_factor * linear_speed + (1 - self.smoothing_factor) * self.prev_linear
        angular_speed = self.smoothing_factor * angular_speed + (1 - self.smoothing_factor) * self.prev_angular
        
        self.prev_linear = linear_speed
        self.prev_angular = angular_speed
        
        return linear_speed, angular_speed, rows_occupied, rows_error, horizontal_error
    
    def calculate_wheel_speeds(self, linear_speed, angular_speed):
        """
        Calculate left and right wheel speeds
        
        Formula:
        left_wheel = linear_speed - K * (angular_speed × wheel_base / 2)
        right_wheel = linear_speed + K * (angular_speed × wheel_base / 2)
        
        Args:
            linear_speed: Linear velocity in m/s
            angular_speed: Angular velocity in rad/s
        
        Returns:
            tuple: (left_wheel_speed, right_wheel_speed) in m/s
        """
        # Calculate turn component
        turn_component = self.wheel_gain * (angular_speed * self.wheel_base / 2)
        
        # Calculate individual wheel speeds
        left_wheel = linear_speed + turn_component
        right_wheel = linear_speed - turn_component
        
        return left_wheel, right_wheel
    
    def get_control_command(self, bbox, screen_width, screen_height):
        """Get complete control command with wheel speeds"""
        linear_speed, angular_speed, rows_occupied, rows_error, horizontal_error = \
            self.calculate_velocities(bbox, screen_width, screen_height)
        
        # Calculate wheel speeds
        left_wheel, right_wheel = self.calculate_wheel_speeds(linear_speed, angular_speed)
        
        # Determine actions
        if rows_occupied >= self.stop_rows:
            action = "EMERGENCY STOP"
        elif abs(rows_error) < self.linear_dead_zone:
            action = "HOLD POSITION"
        elif rows_error > 0:
            action = "MOVE FORWARD"
        else:
            action = "MOVE BACKWARD"
        
        if abs(horizontal_error) < self.angular_dead_zone:
            turn_dir = "STRAIGHT"
        elif horizontal_error > 0:
            turn_dir = "TURN RIGHT"
        else:
            turn_dir = "TURN LEFT"
        
        # Distance status
        if rows_occupied < 2:
            distance_status = "VERY FAR"
        elif rows_occupied < 3:
            distance_status = "FAR"
        elif rows_occupied < 4:
            distance_status = "OPTIMAL"
        elif rows_occupied < 5:
            distance_status = "CLOSE"
        else:
            distance_status = "VERY CLOSE"
        
        return {
            'linear_speed_ms': linear_speed,
            'linear_speed_kmh': linear_speed * 3.6,
            'angular_speed_rad': angular_speed,
            'angular_speed_degs': np.degrees(angular_speed),
            'left_wheel_ms': left_wheel,
            'right_wheel_ms': right_wheel,
            'action': action,
            'turn_dir': turn_dir,
            'rows_occupied': rows_occupied,
            'rows_error': rows_error,
            'horizontal_error': horizontal_error,
            'distance_status': distance_status
        }