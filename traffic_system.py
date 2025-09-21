# d:\Smart Ambulance Traffic\core\traffic_system.py

import time
import cv2
import constants

class TrafficSystem:
    """
    Encapsulates the logic for a timer-based traffic light system
    that cycles between North-South and East-West phases.
    """
    def __init__(self):
        # --- Color Mapping for Drawing ---
        self.color_map = {'RED': (0, 0, 255), 'YELLOW': (0, 255, 255), 'GREEN': (0, 255, 0)}

        # --- Core State ---
        # A phase can be 'NS_GREEN', 'NS_YELLOW', 'EW_GREEN', 'EW_YELLOW'
        self.current_phase = 'NS_GREEN'
        self.light_states = {lane: 'RED' for lane in constants.LANES}
        self.phase_timer = time.time() # Timer to track how long a phase has been active

        # Update the initial light states based on the starting phase
        self._update_lights_for_phase()

    def _update_lights_for_phase(self):
        """Helper function to set the light colors based on the current phase."""
        if self.current_phase == 'NS_GREEN':
            self.light_states['north'] = 'GREEN'
            self.light_states['south'] = 'GREEN'
            self.light_states['east'] = 'RED'
            self.light_states['west'] = 'RED'
        elif self.current_phase == 'NS_YELLOW':
            self.light_states['north'] = 'YELLOW'
            self.light_states['south'] = 'YELLOW'
            self.light_states['east'] = 'RED'
            self.light_states['west'] = 'RED'
        elif self.current_phase == 'EW_GREEN':
            self.light_states['north'] = 'RED'
            self.light_states['south'] = 'RED'
            self.light_states['east'] = 'GREEN'
            self.light_states['west'] = 'GREEN'
        elif self.current_phase == 'EW_YELLOW':
            self.light_states['north'] = 'RED'
            self.light_states['south'] = 'RED'
            self.light_states['east'] = 'YELLOW'
            self.light_states['west'] = 'YELLOW'

    def tick(self):
        """
        Executes one cycle of the timer-based logic.
        This function should be called repeatedly in your main loop.
        """
        # Calculate how long the current phase has been active
        time_in_phase = time.time() - self.phase_timer

        # --- State Machine Logic ---
        if self.current_phase == 'NS_GREEN':
            # If the green light duration is over, switch to yellow
            if time_in_phase > constants.GREEN_LIGHT_DURATION_DENSITY:
                self.current_phase = 'NS_YELLOW'
                self.phase_timer = time.time() # Reset the timer for the new phase

        elif self.current_phase == 'NS_YELLOW':
            # If the yellow light duration is over, switch to the next phase (EW_GREEN)
            if time_in_phase > constants.YELLOW_LIGHT_DURATION:
                self.current_phase = 'EW_GREEN'
                self.phase_timer = time.time()

        elif self.current_phase == 'EW_GREEN':
            # If the green light duration is over, switch to yellow
            if time_in_phase > constants.GREEN_LIGHT_DURATION_DENSITY:
                self.current_phase = 'EW_YELLOW'
                self.phase_timer = time.time()

        elif self.current_phase == 'EW_YELLOW':
            # If the yellow light duration is over, switch back to the first phase (NS_GREEN)
            if time_in_phase > constants.YELLOW_LIGHT_DURATION:
                self.current_phase = 'NS_GREEN'
                self.phase_timer = time.time()

        # After determining the new phase, update the light colors
        self._update_lights_for_phase()

    # --- Unused Functions from previous code ---
    # We keep 'draw_lights_on_frame' for the GUI, but the rest are not needed for this logic.

    def draw_lights_on_frame(self, frame, lane_name):
        """Draws the current traffic light state onto a frame."""
        if frame is None:
            return None
        pos = (frame.shape[1] - 30, 30)
        state = self.light_states.get(lane_name, 'RED')
        color = self.color_map.get(state, (255, 255, 255))
        cv2.circle(frame, pos, 15, color, -1)
        return frame

    def update_detection_results(self, lane, vehicle_count, ambulance_detected):
        # This function is not used in the timer-based logic, but we keep it
        # to prevent errors if other parts of the code still call it.
        pass