# d:\Smart Ambulance Traffic\core\constants.py

# ===================================================================
# CORE CONFIGURATION
# This file contains all shared settings for the traffic system.
# ===================================================================

# --- Model Configuration ---
YOLO_MODEL_PATH = "yolov8n.pt"

# --- Video Processing Settings ---
RESIZE_WIDTH = 640
RESIZE_HEIGHT = 480
PROCESS_EVERY_NTH_FRAME = 5 # Process frames more frequently for smoother video

# --- Traffic Light Timings (in SECONDS for timer logic) ---
GREEN_LIGHT_DURATION_DENSITY = 10  # Green light for 10 seconds
YELLOW_LIGHT_DURATION = 3      # Yellow light for 3 seconds
GREEN_LIGHT_GRACE_PERIOD = 2   # How long to wait before switching from green

# --- Road Layout Configuration ---
# CRITICAL FIX: Added the missing LANES variable
LANES = ['north', 'south', 'east', 'west']

# --- Vehicle Detection Classes (from original file) ---
VEHICLE_CLASSES = [2, 5, 7]  # car, bus, truck
AMBULANCE_CLASS = 8 # This should match the class ID for ambulance in your model