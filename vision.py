# d:\Smart Ambulance Traffic\core\vision.py

import cv2
import threading
import numpy as np  # <-- CRITICAL FIX: Added the missing import for NumPy
import time
from ultralytics import YOLO
import constants

class VisionProcessor:
    """
    Handles video capture, frame splitting for 360 view, and object detection.
    """
    def __init__(self, video_source=0, lane_name="default"):
        self.model = YOLO(constants.YOLO_MODEL_PATH)
        self.video_source = video_source
        self.lane_name = lane_name

        self.cap = cv2.VideoCapture(video_source)
        if not self.cap.isOpened():
            raise IOError(f"Failed to open video source: {video_source}")

        self.frame_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.frame_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        # Calculate new height based on aspect ratio of the resize width
        self.resize_height = int(constants.RESIZE_WIDTH * (self.frame_height / self.frame_width))
        self.resize_width = constants.RESIZE_WIDTH

        # Threading for Lag-Free Video
        self.latest_frame = None
        self.lock = threading.Lock()
        self.running = True
        self.thread = threading.Thread(target=self._reader, daemon=True)
        self.thread.start()

    def _reader(self):
        """Reads frames from the video source in a background thread."""
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                # If the video ends, loop it back to the beginning
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
            with self.lock:
                self.latest_frame = frame
        self.cap.release()

    def read(self):
        """Returns the latest frame read by the background thread."""
        with self.lock:
            if self.latest_frame is not None:
                return True, self.latest_frame.copy()
        return False, None

    def split_360_frame(self, frame):
        """Splits a 360° frame into four quadrants for each lane."""
        height, width, _ = frame.shape
        # Defines the regions for North, South, East, and West
        regions = {
            'north': frame[0:height//2, width//4:3*width//4],
            'south': frame[height//2:height, width//4:3*width//4],
            'east': frame[height//4:3*height//4, width//2:width],
            'west': frame[height//4:3*height//4, 0:width//2]
        }
        return regions

    def process_frame(self, frame_section):
        """Processes a single frame section (quadrant) from the 360° view."""
        vehicle_count = 0
        ambulance_detected = False

        # Run detection on the small frame section
        results = self.model(frame_section, verbose=False)
        annotated_frame = results[0].plot()

        # Count vehicles and ambulances in the results
        for r in results:
            for box in r.boxes:
                class_id = int(box.cls[0])
                if class_id in constants.VEHICLE_CLASSES:
                    vehicle_count += 1
                if class_id == constants.AMBULANCE_CLASS:
                    ambulance_detected = True

        return annotated_frame, vehicle_count, ambulance_detected

    def stop(self):
        """Signals the reader thread to stop."""
        self.running = False
        if self.thread.is_alive():
            self.thread.join()