# ===================================================================
# ALL IMPORTS
# ===================================================================
import os
import sys
import cv2
import threading
import time
from tkinter import Tk, filedialog
import numpy as np

# Add the project root to the Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

from audio import audio_listener_thread
from vision import VisionProcessor
from traffic_system import TrafficSystem
import constants

try:
    import pygame
    from Simulation.traffic_gui import TrafficLight, BLACK, WHITE
except ImportError:
    print("Warning: Pygame or traffic_gui.py not found. GUI simulation cannot run.")
    pygame = None

# ===================================================================
# SHARED STATE & APPLICATION SETUP
# ===================================================================
state_lock = threading.Lock()
traffic_system = TrafficSystem()
last_frames = {lane: np.zeros((constants.RESIZE_HEIGHT // 2, constants.RESIZE_WIDTH // 2, 3), dtype=np.uint8) for lane in constants.LANES}
stop_event = threading.Event()

def select_video_source():
    """Opens a file dialog for selecting the 360° camera feed."""
    try:
        root = Tk()
        root.withdraw()
        print("\n--- Please Select 360° Camera Video Feed ---")
        filepath = filedialog.askopenfilename(
            title="Select 360° camera video feed",
            filetypes=[("Video Files", "*.mp4 *.avi *.mov *.mkv"), ("All Files", "*.*")]
        )
        if not filepath:
            print("❌ Canceled video selection. Exiting application.")
            return None
        print(f"✅ Selected: {os.path.basename(filepath)}")
        root.destroy()
        return filepath
    except Exception as e:
        print(f"Warning: Could not open GUI file dialog ({e}).")
        return input("Enter path for 360° camera feed: ").strip().strip('"')

def pre_flight_checks(video_source):
    """Checks for essential files before starting."""
    print("--- Running Pre-flight Checks ---")
    if not os.path.exists(constants.YOLO_MODEL_PATH):
        print(f"❌ ERROR: YOLO model file not found at '{constants.YOLO_MODEL_PATH}'")
        return False
    if not str(video_source).isdigit() and not os.path.exists(video_source):
        print(f"❌ ERROR: Video file not found at '{video_source}'")
        return False
    print("✅ All checks passed.")
    return True

def handle_input():
    """Processes Pygame events."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False
    return True

def system_logic_thread():
    """Dedicated thread for the main traffic system logic."""
    print("⚙️ System logic thread started.")
    while not stop_event.is_set():
        with state_lock:
            traffic_system.tick()
        time.sleep(0.1)
    print("System logic thread stopped.")

# ===================================================================
# 360 VIDEO PROCESSING THREAD
# ===================================================================
def video_processing_thread_360(video_source):
    """Processes a single 360° video feed and splits it into regions."""
    global last_frames
    try:
        vision_processor = VisionProcessor(video_source=video_source, lane_name="360_feed")
    except Exception as e:
        print(f"---!!! ERROR !!!--- Could not start video processing: {e}")
        return

    while not stop_event.is_set():
        success, frame = vision_processor.read()
        if not success or frame is None:
            time.sleep(0.1)
            continue

        resized_frame = cv2.resize(frame, (constants.RESIZE_WIDTH, constants.RESIZE_HEIGHT))
        lane_frames = vision_processor.split_360_frame(resized_frame)
        processed_frames = {}
        for lane, lane_frame in lane_frames.items():
            _, vehicle_count, ambulance_detected = vision_processor.process_frame(lane_frame)
            with state_lock:
                traffic_system.update_detection_results(lane, vehicle_count, ambulance_detected)
            processed_frames[lane] = lane_frame

        with state_lock:
            last_frames.update(processed_frames)
        time.sleep(1 / 30)

    vision_processor.stop()
    print("🛑 360° Video processing thread stopped.")

# ===================================================================
# DRAWING SCREEN (WITH NEW LABELS AND STATUS BOX)
# ===================================================================
def draw_screen(screen, fonts):
    """Draws all elements, including new labels and status box."""
    screen.fill(BLACK)

    # --- 1. Draw Video Feeds ---
    q_height = constants.RESIZE_HEIGHT // 2
    q_width = constants.RESIZE_WIDTH // 2
    
    with state_lock:
        north_img = cv2.cvtColor(cv2.resize(last_frames['north'], (q_width, q_height)), cv2.COLOR_BGR2RGB)
        south_img = cv2.cvtColor(cv2.resize(last_frames['south'], (q_width, q_height)), cv2.COLOR_BGR2RGB)
        east_img = cv2.cvtColor(cv2.resize(last_frames['east'], (q_width, q_height)), cv2.COLOR_BGR2RGB)
        west_img = cv2.cvtColor(cv2.resize(last_frames['west'], (q_width, q_height)), cv2.COLOR_BGR2RGB)

    screen.blit(pygame.image.frombuffer(north_img.tobytes(), (q_width, q_height), "RGB"), (q_width // 2, 0))
    screen.blit(pygame.image.frombuffer(south_img.tobytes(), (q_width, q_height), "RGB"), (q_width // 2, q_height))
    screen.blit(pygame.image.frombuffer(east_img.tobytes(), (q_width, q_height), "RGB"), (q_width, q_height // 2))
    screen.blit(pygame.image.frombuffer(west_img.tobytes(), (q_width, q_height), "RGB"), (0, q_height // 2))

    # --- 2. Draw Road Labels (N, S, W, E) ---
    label_n = fonts['large'].render('N', True, WHITE)
    label_s = fonts['large'].render('S', True, WHITE)
    label_w = fonts['large'].render('W', True, WHITE)
    label_e = fonts['large'].render('E', True, WHITE)
    screen.blit(label_n, (constants.RESIZE_WIDTH // 2 - 10, 10))
    screen.blit(label_s, (constants.RESIZE_WIDTH // 2 - 10, constants.RESIZE_HEIGHT - 40))
    screen.blit(label_w, (10, constants.RESIZE_HEIGHT // 2 - 20))
    screen.blit(label_e, (constants.RESIZE_WIDTH - 30, constants.RESIZE_HEIGHT // 2 - 20))

    # --- 3. Draw Signal Status Box ---
    status_box = pygame.Rect(constants.RESIZE_WIDTH - 200, 10, 190, 140)
    pygame.draw.rect(screen, (40, 40, 40), status_box)
    pygame.draw.rect(screen, WHITE, status_box, 1)

    title = fonts['normal'].render('Signal Status', True, WHITE)
    screen.blit(title, (status_box.x + 10, status_box.y + 10))

    y_offset = status_box.y + 40
    color_map_text = {'RED': (255, 100, 100), 'YELLOW': (255, 255, 100), 'GREEN': (100, 255, 100)}
    
    with state_lock:
        for lane in constants.LANES:
            state = traffic_system.light_states.get(lane, 'RED')
            lane_text = fonts['small'].render(f"{lane.capitalize()}:", True, WHITE)
            state_text = fonts['small'].render(state, True, color_map_text[state])
            
            screen.blit(lane_text, (status_box.x + 15, y_offset))
            screen.blit(state_text, (status_box.x + 90, y_offset))
            y_offset += 22

    pygame.display.flip()

# ===================================================================
# MAIN
# ===================================================================
def main():
    if pygame is None: return

    processing_threads = []
    pygame.init()

    try:
        screen = pygame.display.set_mode((constants.RESIZE_WIDTH, constants.RESIZE_HEIGHT))
        pygame.display.set_caption("Smart Traffic System - 360° View")
        fonts = {
            'normal': pygame.font.Font(None, 28),
            'small': pygame.font.Font(None, 24),
            'large': pygame.font.Font(None, 40)
        }
        clock = pygame.time.Clock()

        video_source = select_video_source()
        if not video_source or not pre_flight_checks(video_source):
            sys.exit(1)

        vision_thread = threading.Thread(target=video_processing_thread_360, args=(video_source,))
        logic_thread = threading.Thread(target=system_logic_thread, daemon=True)
        
        vision_thread.start()
        logic_thread.start()
        
        processing_threads.extend([vision_thread, logic_thread])

        while True:
            if not handle_input():
                break
            draw_screen(screen, fonts)
            clock.tick(30)

    except KeyboardInterrupt:
        print("\nShutdown signal received.")
    finally:
        stop_event.set()
        print("Waiting for threads to finish...")
        for thread in processing_threads:
            thread.join()
        pygame.quit()
        print("All threads stopped. Exiting.")

if __name__ == "__main__":
    main()