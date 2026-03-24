"""
Color definitions and HSV ranges for color detection
"""

# ==================== COLOR DETECTION CONFIGURATION ====================
HSV_RANGES = {
    "red":     ([0, 60, 40], [10, 255, 255]),
    "red2":    ([170, 60, 40], [180, 255, 255]),
    "green":   ([36, 50, 70], [89, 255, 255]),
    "blue":    ([90, 50, 70], [128, 255, 255]),
    "yellow":  ([20, 100, 100], [30, 255, 255]),
    "violet":  ([130, 50, 50], [160, 255, 255]),
    "orange":  ([10, 100, 100], [25, 255, 255]),
    "black":   ([0, 0, 0], [180, 255, 50]),
    "white":   ([0, 0, 200], [180, 30, 255])
}

SV_THRESHOLDS = {
    "red":    {"s_min": 80, "v_min": 70},
    "green":  {"s_min": 60, "v_min": 70},
    "blue":   {"s_min": 60, "v_min": 70},
    "yellow": {"s_min": 90, "v_min": 100},
    "violet": {"s_min": 50, "v_min": 70},
    "orange": {"s_min": 100, "v_min": 100},
    "black":  {"s_min": 0, "v_min": 0},
    "white":  {"s_min": 0, "v_min": 200}
}

COLORS = {
    'chair': (255, 0, 0),
    'bottle': (0, 0, 255),
    'cellphone': (255, 255, 0),
    'person': (0, 255, 0),
    'torso': (255, 0, 255),
    'torso_matched': (0, 0, 0),
    'torso_locked': (0, 0, 255)
}