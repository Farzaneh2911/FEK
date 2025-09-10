import pyautogui
from threading import Thread, Event, Lock
import mediapipe as mp
from contextlib import contextmanager
import time
import cv2
import logging
from dataclasses import dataclass
from typing import Dict, Any, Optional, List
import json
from pathlib import Path

from virtualkeyboard import EnhancedVirtualKeyboard
from settings_manager import SettingsManager

# Mac-specific pyautogui settings
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.01  # Reduce pause for better responsiveness on Mac

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class ExpressionState:
    """Comprehensive expression state tracking"""
    smile_active: bool = False
    smile_strength: float = 0.0
    eyebrow_raised: bool = False
    eyebrow_change: float = 0.0
    wink_state: Dict[str, bool] = None
    mouth_open: bool = False
    mouth_aspect_ratio: float = 0.0
    lip_bite_active: bool = False
    lip_pucker_active: bool = False
    blink_detected: bool = False
    
    def __post_init__(self):
        if self.wink_state is None:
            self.wink_state = {'left': False, 'right': False}

@dataclass
class PerformanceMetrics:
    """System performance tracking"""
    total_detections: int = 0
    successful_actions: int = 0
    false_positives: int = 0
    average_latency: float = 0.0
    expressions_per_minute: float = 0.0
    calibration_accuracy: float = 0.0
    last_update_time: float = 0.0

@dataclass
class CalibrationProgress:
    """Calibration progress tracking"""
    smile_progress: float = 0.0
    eyebrow_progress: float = 0.0
    lip_bite_progress: float = 0.0
    lip_pucker_progress: float = 0.0
    overall_complete: bool = False
    phase: str = "environment_setup"  # environment_setup, baseline, expression_specific, validation

class FaceController:
    @contextmanager
    def camera_context(self):
        cam = cv2.VideoCapture(0)
        if not cam.isOpened():
            raise RuntimeError("Camera not available")
        try:
            # Mac-optimized camera settings
            cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cam.set(cv2.CAP_PROP_FPS, 30)
            cam.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce buffer for lower latency on Mac
            yield cam
        finally:
            cam.release()

    def __init__(self, config_file="face_control_config.json", study_mode=False, data_collector=None, participant_id=None):
        # Initialize settings manager
        self.study_mode = study_mode
        self.data_collector = data_collector
        self.participant_id = participant_id
        try:
            self.settings_manager = SettingsManager(config_file)
            logger.info("Settings manager initialized successfully")
        except Exception as e:
            logger.warning(f"Settings manager initialization failed: {e}, using defaults")
            self.settings_manager = None
            self._init_default_settings()

        # Initialize comprehensive state tracking
        self.expression_state = ExpressionState()
        self.performance_metrics = PerformanceMetrics()
        self.calibration_progress = CalibrationProgress()
        
        # Action history for feedback timeline
        self.action_history: List[Dict[str, Any]] = []
        self.max_history = 20
        
        # Enhanced calibration tracking
        self.calibration_data = {
            'smile': {'samples': [], 'frames': 0, 'baseline': None},
            'eyebrow': {'samples': [], 'frames': 0, 'baseline': None},
            'lip_bite': {'samples': [], 'frames': 0, 'baseline': None},
            'lip_pucker': {'samples': [], 'frames': 0, 'baseline': None}
        }
        
        # Load settings
        if self.settings_manager:
            self._load_settings_from_manager()
        
        # Screen dimensions (Mac-specific handling)
        self.screen_w = 0
        self.screen_h = 0

        # Enhanced state tracking
        self.prev_nose_y = None
        self.eyes_closed_start = None
        self.last_blink_time = 0
        self.eyebrow_prev_state = False
        self.eyebrow_mode_active = False
        self.eyebrow_mode_active = False
        self.eyebrow_last_time = 0
        self.mouth_open_start = None
        self.mouth_last_toggle = 0
        self.keyboard_opened = False

        # Comprehensive expression detection variables
        self._init_expression_detection_state()

        # Threading with enhanced synchronization
        self.stop_event = Event()
        self.lock = Lock()
        self.face_thread = None

        # Virtual keyboard with enhanced features
        try:
            self.virtual_keyboard = EnhancedVirtualKeyboard()
            if self.virtual_keyboard:
                # Pass state references to keyboard for real-time updates
                self.virtual_keyboard.set_state_references(
                    self.expression_state,
                    self.performance_metrics,
                    self.calibration_progress,
                    self.action_history
                )
            logger.info("Enhanced virtual keyboard initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize virtual keyboard: {e}")
            self.virtual_keyboard = None

        # MediaPipe face mesh with enhanced settings
        self.face_mesh = mp.solutions.face_mesh.FaceMesh(
            refine_landmarks=True,
            min_detection_confidence=0.6,  # Slightly higher for better accuracy
            min_tracking_confidence=0.7,   # Higher tracking confidence
            max_num_faces=1                # Only track one face for performance
        )
        
        # Enhanced timing tracking
        self.frame_timing = {'last_process': 0, 'intervals': []}
        self.detection_timing = {}
        
        logger.info("Enhanced FaceController initialized with comprehensive features")

    def _init_default_settings(self):
        """Initialize default settings when settings manager is unavailable"""
        self.sensitivity = 2.7
        self.movement_range = 0.8
        self.nod_threshold = 0.035
        self.blink_threshold = 0.032
        self.blink_duration_threshold = 0.1
        self.click_interval = 1.0
        self.mouth_open_threshold = 0.5
        self.mouth_open_duration = 1.0
        self.smile_threshold = 0.08
        self.smile_duration = 0.8
        self.lip_bite_threshold = 0.05
        self.lip_bite_duration = 0.5
        self.pucker_threshold = 0.015
        self.pucker_short_duration = 0.3
        self.pucker_long_duration = 0.6
        self.eyebrow_threshold = 0.008
        self.eyebrow_debounce = 1.5
        self.toggle_debounce = 1.0
        self.scroll_amount = 3
        self.debug_output_interval = 90
        self.eyebrow_deadband = 0.002  # Deadband for eyebrow resets
       
        self.symbols_movement_threshold = 0.08
        self.symbols_movement_cooldown = 0.15
        self.symbols_movement_debounce = 0.05

    def _load_settings_from_manager(self):
        """Load all settings from the settings manager"""
        if not self.settings_manager:
            return
            
        settings_map = {
            'sensitivity': 'sensitivity',
            'movement_range': 'movement_range', 
            'nod_threshold': 'nod_threshold',
            'blink_threshold': 'blink_threshold',
            'blink_duration_threshold': 'blink_duration_threshold',
            'click_interval': 'click_interval',
            'mouth_open_threshold': 'mouth_open_threshold',
            'mouth_open_duration': 'mouth_open_duration',
            'smile_threshold': 'smile_threshold',
            'smile_duration': 'smile_duration',
            'lip_bite_threshold': 'lip_bite_threshold',
            'lip_bite_duration': 'lip_bite_duration',
            'pucker_threshold': 'pucker_threshold',
            'pucker_short_duration': 'pucker_short_duration',
            'pucker_long_duration': 'pucker_long_duration',
            'eyebrow_threshold': 'eyebrow_threshold',
            'eyebrow_debounce': 'eyebrow_debounce',
            'toggle_debounce': 'toggle_debounce',
            'scroll_amount': 'scroll_amount',
            'debug_output_interval': 'debug_output_interval'
        }
        
        for attr_name, setting_name in settings_map.items():
            value = self.settings_manager.get_setting(setting_name)
            if value is not None:
                setattr(self, attr_name, value)

    def _init_expression_detection_state(self):
        """Initialize all expression detection state variables"""
        # Smile detection
        self.smile_start = None
        self.smile_last_toggle = 0
        
        # Lip bite detection  
        self.lip_bite_start = None
        self.lip_bite_last_action = 0
        
        # Lip pucker detection
        self.pucker_start = None
        self.pucker_last_action = 0
        
        # Eyebrow detection
        self.eyebrow_baseline = None
        self.forehead_baseline = None
        self.baseline_frames = 0
        self.baseline_samples = []
        self.frame_count = 0

        # Wink detection state
        self.left_wink_start = None
        self.right_wink_start = None
        self.last_wink_time = 0

    def add_action_to_history(self, action_type: str, details: Dict[str, Any]):
        """Add an action to the history for feedback timeline"""
        action_entry = {
            'timestamp': time.time(),
            'action_type': action_type,
            'details': details,
            'latency': details.get('processing_time', 0)
        }
        
        self.action_history.append(action_entry)
        if len(self.action_history) > self.max_history:
            self.action_history.pop(0)

    def update_performance_metrics(self):
        """Update comprehensive performance metrics"""
        current_time = time.time()
        
        # Update detection count
        self.performance_metrics.total_detections += 1
        
        # Calculate expressions per minute
        if self.performance_metrics.last_update_time > 0:
            time_diff = current_time - self.performance_metrics.last_update_time
            if time_diff > 0:
                recent_actions = len([a for a in self.action_history 
                                    if current_time - a['timestamp'] < 60])
                self.performance_metrics.expressions_per_minute = recent_actions
        
        # Calculate average latency from recent actions
        recent_latencies = [a.get('latency', 0) for a in self.action_history[-10:]]
        if recent_latencies:
            self.performance_metrics.average_latency = sum(recent_latencies) / len(recent_latencies)
        
        self.performance_metrics.last_update_time = current_time

    def update_calibration_progress(self):
        """Update calibration progress for all expressions"""
        # Smile calibration progress
        smile_target = 60
        self.calibration_progress.smile_progress = min(
            self.calibration_data['smile']['frames'] / smile_target, 1.0
        )
        
        # Eyebrow calibration progress  
        eyebrow_target = 90
        self.calibration_progress.eyebrow_progress = min(
            self.calibration_data['eyebrow']['frames'] / eyebrow_target, 1.0
        )
        
        # Lip bite calibration progress
        lip_bite_target = 60
        self.calibration_progress.lip_bite_progress = min(
            self.calibration_data['lip_bite']['frames'] / lip_bite_target, 1.0
        )
        
        # Lip pucker calibration progress
        pucker_target = 60
        self.calibration_progress.lip_pucker_progress = min(
            self.calibration_data['lip_pucker']['frames'] / pucker_target, 1.0
        )
        
        # Overall completion
        self.calibration_progress.overall_complete = (
            self.calibration_progress.smile_progress >= 1.0 and
            self.calibration_progress.eyebrow_progress >= 1.0
        )
        
        # Update calibration phase
        if self.calibration_progress.overall_complete:
            self.calibration_progress.phase = "validation"
        elif any(p > 0 for p in [self.calibration_progress.smile_progress, 
                               self.calibration_progress.eyebrow_progress]):
            self.calibration_progress.phase = "expression_specific"
        else:
            self.calibration_progress.phase = "baseline"

    def cursor_movement(self, landmarks):
        """Enhanced cursor movement with Mac-specific optimizations"""
        nose = landmarks[1]
        x = (nose.x - 0.5) * self.sensitivity * self.screen_w / self.movement_range + self.screen_w / 2
        y = (nose.y - 0.5) * self.sensitivity * self.screen_h / self.movement_range + self.screen_h / 2
        
         # If symbols palette is active, use head movement for selection
        if self.virtual_keyboard and self.virtual_keyboard.symbols_palette_active:
            # Calculate relative movement from center
            # Note: MediaPipe Y-axis is inverted (0=top, 1=bottom), so we invert it for intuitive control
            direction_x = nose.x - 0.5
            direction_y = -(nose.y - 0.5)  # Invert Y-axis so up=positive, down=negative
            
            # Debug: Print head position occasionally
            if hasattr(self, 'debug_counter'):
                self.debug_counter += 1
            else:
                self.debug_counter = 0
                
            if self.debug_counter % 60 == 0:  # Every 60 frames
                print(f"👤 Head position: nose.x={nose.x:.3f}, nose.y={nose.y:.3f}, dx={direction_x:.3f}, dy={direction_y:.3f}")
            
            self.virtual_keyboard.move_symbols_hover(direction_x, direction_y)
            return
        # Mac-specific smooth movement
        try:
            pyautogui.moveTo(
                max(0, min(self.screen_w, x)), 
                max(0, min(self.screen_h, y)),
                duration=0  # Instant movement for Mac
            )
        except Exception as e:
            logger.debug(f"Cursor movement error: {e}")

    def head_nod_scrolling(self, nose_y):
        """Enhanced head nod scrolling"""
        if self.prev_nose_y is not None:
            d = nose_y - self.prev_nose_y
            if d > self.nod_threshold:
                try:
                    pyautogui.scroll(-self.scroll_amount)
                    self.add_action_to_history('scroll', {'direction': 'down', 'amount': self.scroll_amount})
                except Exception as e:
                    logger.debug(f"Scroll down error: {e}")
            elif d < -self.nod_threshold:
                try:
                    pyautogui.scroll(self.scroll_amount)
                    self.add_action_to_history('scroll', {'direction': 'up', 'amount': self.scroll_amount})
                except Exception as e:
                    logger.debug(f"Scroll up error: {e}")
        self.prev_nose_y = nose_y

    def enhanced_blink_detection(self, landmarks):
        """Enhanced blink and wink detection with comprehensive state tracking"""
        start_time = time.time()
        now = time.time()
        
        # Calculate eye aspect ratios
        L = abs(landmarks[159].y - landmarks[145].y)  # left eye vertical distance
        R = abs(landmarks[386].y - landmarks[374].y)  # right eye vertical distance
        width = abs(landmarks[454].x - landmarks[234].x)  # face width proxy for normalization
        thresh = self.blink_threshold * width

        left_closed = (L < thresh)
        right_closed = (R < thresh)
        
        # Update expression state
        self.expression_state.wink_state['left'] = left_closed and not right_closed
        self.expression_state.wink_state['right'] = right_closed and not left_closed
        self.expression_state.blink_detected = left_closed and right_closed

        # Left Wink → Backspace
        if left_closed and not right_closed:
            if self.left_wink_start is None:
                self.left_wink_start = now
        else:
            if self.left_wink_start is not None:
                dur = now - self.left_wink_start
                self.left_wink_start = None
                if dur >= self.blink_duration_threshold and (now - self.last_wink_time) > self.click_interval:
                    self.last_wink_time = now
                    try:
                        if self.virtual_keyboard and self.virtual_keyboard.active:
                            self.virtual_keyboard.delete_character()
                            
                        else:
                            pyautogui.press('backspace')
                       
                        # ADD LOGGING FOR LEFT WINK
                        if self.data_collector:
                            self._log_expr_and_key("left_wink", "backspace", start_time,
                                                confidence=0.95, threshold=thresh)
                        processing_time = (time.time() - start_time) * 1000
                        self.add_action_to_history('left_wink', {
                            'action': 'backspace',
                            'duration': dur,
                            'processing_time': processing_time
                        })
                        self.performance_metrics.successful_actions += 1
                        logger.info("👁️ Left wink → Backspace")
                    except Exception as e:
                        logger.debug(f"Error sending backspace on left wink: {e}")

        # Right Wink → Press Hovered
        if right_closed and not left_closed:
            if self.right_wink_start is None:
                self.right_wink_start = now
        else:
            if self.right_wink_start is not None:
                dur = now - self.right_wink_start
                self.right_wink_start = None
                if dur >= self.blink_duration_threshold and (now - self.last_wink_time) > self.click_interval:
                    self.last_wink_time = now
                    try:

                        key_label = 'unknown'
                        if self.virtual_keyboard and self.virtual_keyboard.active:
                            self.virtual_keyboard.press_hovered()
                            
                            if self.virtual_keyboard.hovered is not None:
                                try:   
                                    key_label, _ = self.virtual_keyboard.key_positions[self.virtual_keyboard.hovered]
                                except:
                                    key_label = 'select'
                                   

                        else:
                            pyautogui.click()
                            key_label = 'click'

                         # ADD PROPER LOGGING FOR RIGHT WINK
                        if self.data_collector:
                            self._log_expr_and_key("right_wink", key_label, start_time,
                                                confidence=0.95, threshold=thresh)
                            
                        processing_time = (time.time() - start_time) * 1000
                        self.add_action_to_history('right_wink', {
                            'action': 'press_hovered',
                            'duration': dur,
                            'processing_time': processing_time
                        })
                        self.performance_metrics.successful_actions += 1
                        logger.info("😜 Right wink → Press Hovered")
                    except Exception as e:
                        logger.debug(f"Error sending press hovered on right wink: {e}")

        # Both eyes closed → existing blink action remains unchanged
        # (Implementation would continue here for bilateral blinks)

    def detect_mouth_opening(self, landmarks, now):
        """Enhanced mouth opening detection with state tracking"""
        # Skip mouth opening detection if other expressions are active
        if (self.lip_bite_start is not None or 
            self.pucker_start is not None or 
            self.smile_start is not None):
            return
            
        # Mouth aspect ratio calculation
        up = landmarks[13]
        lo = landmarks[14]
        left = landmarks[78]
        right = landmarks[308]
        mar = abs(up.y - lo.y) / (abs(left.x - right.x) + 1e-6)
        
        # Update expression state
        self.expression_state.mouth_open = mar > self.mouth_open_threshold
        self.expression_state.mouth_aspect_ratio = mar
        
        if mar > self.mouth_open_threshold:
            if self.mouth_open_start is None:
                self.mouth_open_start = now
        else:
            if self.mouth_open_start and now - self.mouth_open_start > self.mouth_open_duration:
                # toggle keyboard, debounced
                if now - self.mouth_last_toggle > self.toggle_debounce:
                    self.mouth_last_toggle = now
                    if self.virtual_keyboard:
                        if self.keyboard_opened:
                            self.virtual_keyboard.stop()
                            self.keyboard_opened = False
                            self.add_action_to_history('mouth_close', {'action': 'keyboard_closed'})
                            logger.info("Mouth close → keyboard closed")
                        else:
                            self.virtual_keyboard.start()
                            self.keyboard_opened = True
                            self.add_action_to_history('mouth_open', {'action': 'keyboard_opened'})
                            logger.info("Mouth close → keyboard opened")
                self.mouth_open_start = None

    def detect_smile(self, landmarks, now):
        """Enhanced smile detection with comprehensive state tracking"""
        start_time = time.time()
        
        try:
            # Get mouth corner landmarks
            left_corner = landmarks[61]   # Left mouth corner
            right_corner = landmarks[291] # Right mouth corner
            mouth_center_x = (left_corner.x + right_corner.x) / 2
            mouth_center_y = (landmarks[13].y + landmarks[14].y) / 2  # Average of upper and lower lip center
            
            # Calculate smile metrics
            left_corner_height = mouth_center_y - left_corner.y
            right_corner_height = mouth_center_y - right_corner.y
            mouth_width = abs(right_corner.x - left_corner.x)
            
            # Average corner elevation (smile indicator)
            avg_corner_elevation = (left_corner_height + right_corner_height) / 2
            
            # Normalize by face width for consistent detection across distances
            face_width = abs(landmarks[454].x - landmarks[234].x)
            normalized_elevation = avg_corner_elevation / (face_width + 1e-6)
            mouth_width_normalized = mouth_width / (face_width + 1e-6)
            
            # Update calibration data
            if self.calibration_data['smile']['frames'] < 60:
                self.calibration_data['smile']['samples'].append((normalized_elevation, mouth_width_normalized))
                self.calibration_data['smile']['frames'] += 1
                
                if self.calibration_data['smile']['frames'] == 60:
                    # Calculate baseline averages
                    elevation_baseline = sum(sample[0] for sample in self.calibration_data['smile']['samples']) / len(self.calibration_data['smile']['samples'])
                    width_baseline = sum(sample[1] for sample in self.calibration_data['smile']['samples']) / len(self.calibration_data['smile']['samples'])
                    self.calibration_data['smile']['baseline'] = (elevation_baseline, width_baseline)
                    logger.info(f"😊 Smile baseline established: elevation={elevation_baseline:.4f}, width={width_baseline:.4f}")
                    print("✅ Smile calibration complete! Try smiling to toggle uppercase mode.")
                return

            if self.calibration_data['smile']['baseline'] is None:
                return

            # Calculate changes from baseline
            elevation_change = normalized_elevation - self.calibration_data['smile']['baseline'][0]
            width_change = mouth_width_normalized - self.calibration_data['smile']['baseline'][1]
            
            # Combined smile metric
            smile_strength = elevation_change + (width_change * 0.5)
            
            # Update expression state
            self.expression_state.smile_strength = smile_strength
            self.expression_state.smile_active = smile_strength > self.smile_threshold
            
            

            # Debug output at interval specified in settings
            if self.frame_count % self.debug_output_interval == 0:
                logger.info(f"😊 Smile metrics - Elevation: {elevation_change:.4f}, Width: {width_change:.4f}, Combined: {smile_strength:.4f}")
                mode_status = "UPPERCASE" if hasattr(self, 'uppercase_mode') and self.uppercase_mode else "lowercase"
                print(f"😊 Smile strength: {smile_strength:.4f} | Mode: {mode_status}")
            
            # Detect sustained smile
            is_smiling = smile_strength > self.smile_threshold
        
            if is_smiling:
                if self.smile_start is None:
                    self.smile_start = now
                    logger.debug(f"😊 Smile started, strength: {smile_strength:.4f}")
                elif (now - self.smile_start) >= self.smile_duration:
                    # Trigger action WHILE STILL SMILING after duration
                    if (now - self.smile_last_toggle) > self.toggle_debounce:
                        self.smile_last_toggle = now
                        if self.virtual_keyboard and self.virtual_keyboard.active:
                            self.virtual_keyboard.insert_space()
                            

                            processing_time = (time.time() - start_time) * 1000
                            self.add_action_to_history('smile', {
                                'action': 'insert_space',
                                'strength': smile_strength,
                                'duration': now - self.smile_start,
                                'processing_time': processing_time
                            })
                            self.performance_metrics.successful_actions += 1
                            self._log_expr_and_key("smile", "space", start_time,
                                           confidence=smile_strength, threshold=self.smile_threshold)
                            logger.info("😊 Smile → Insert space")
                            print("😊 Smile → Insert space")
                        self.smile_start = None  # Reset to allow next trigger
            else:
                # Not smiling anymore, reset the timer
                self.smile_start = None
                            
        except Exception as e:
            logger.debug(f"Error in smile detection: {e}")

    def detect_eyebrow_raise(self, landmarks, now):
        """Enhanced eyebrow detection with comprehensive state tracking"""
        start_time = time.time()
        
        try:
            # Get forehead points (these move with eyebrow raises)
            forehead_center = landmarks[9].y
            forehead_left = landmarks[151].y
            
            # Get eyebrow points
            left_brow_outer = landmarks[70].y
            left_brow_inner = landmarks[107].y
            right_brow_outer = landmarks[296].y
            right_brow_inner = landmarks[336].y
            
            # Average eyebrow position
            avg_brow_y = (left_brow_outer + left_brow_inner + right_brow_outer + right_brow_inner) / 4
            
            # Get eye reference (stable reference point)
            left_eye_center = (landmarks[145].y + landmarks[159].y) / 2
            right_eye_center = (landmarks[374].y + landmarks[386].y) / 2
            avg_eye_y = (left_eye_center + right_eye_center) / 2
            
            # Calculate the key metrics
            brow_eye_distance = avg_eye_y - avg_brow_y
            forehead_eye_distance = avg_eye_y - forehead_center
            
            # Update calibration data
            if self.calibration_data['eyebrow']['frames'] < 90:
                self.calibration_data['eyebrow']['samples'].append((brow_eye_distance, forehead_eye_distance))
                self.calibration_data['eyebrow']['frames'] += 1
                
                if self.calibration_data['eyebrow']['frames'] == 90:
                    # Calculate average baseline
                    brow_baseline = sum(sample[0] for sample in self.calibration_data['eyebrow']['samples']) / len(self.calibration_data['eyebrow']['samples'])
                    forehead_baseline = sum(sample[1] for sample in self.calibration_data['eyebrow']['samples']) / len(self.calibration_data['eyebrow']['samples'])
                    self.calibration_data['eyebrow']['baseline'] = (brow_baseline, forehead_baseline)
                   
                    
                    logger.info(f"🎯 Eyebrow baseline: {brow_baseline:.4f}, Forehead: {forehead_baseline:.4f}")
                    print("✅ Eyebrow calibration complete! Try raising your eyebrows now.")
                return
            
            if self.calibration_data['eyebrow']['baseline'] is None:
                return
                
            # Calculate changes from baseline
            brow_change = brow_eye_distance - self.calibration_data['eyebrow']['baseline'][0]
            forehead_change = forehead_eye_distance - self.calibration_data['eyebrow']['baseline'][1]
            
            # Use combined metric
            combined_change = (brow_change + forehead_change) / 2

            

            # Debug output EVERY frame during testing
            if self.frame_count % 60 == 0:  # Every second at 60fps
               print(f"🤨 Eyebrow: {combined_change:.4f} (threshold: {self.eyebrow_threshold:.4f})")
    
            
            if combined_change > self.eyebrow_threshold and (now - self.eyebrow_last_time) > self.eyebrow_debounce:
                self.eyebrow_last_time = now
                if self.virtual_keyboard:
                    self.virtual_keyboard.set_uppercase_mode(True)
                    
                    # LOG THE ACTION
                    if self.data_collector:
                        self._log_expr_and_key("eyebrow_up", "UPPERCASE", start_time,
                                            confidence=combined_change, threshold=self.eyebrow_threshold)
                    # Add to action history
                    processing_time = (time.time() - start_time) * 1000
                    self.add_action_to_history('eyebrow_raise', {
                        'action': 'uppercase_mode',
                        'change': combined_change,
                        'processing_time': processing_time
                    })
                    self.performance_metrics.successful_actions += 1
                    logger.info("🤨 Eyebrow raise → UPPERCASE mode")

            elif combined_change < -self.eyebrow_threshold * 0.5 and (now - self.eyebrow_last_time) > self.eyebrow_debounce:
                if self.virtual_keyboard.uppercase_mode:  
                    self.eyebrow_last_time = now
                    self.virtual_keyboard.set_uppercase_mode(False)
                    
                    # LOG THE ACTION
                    if self.data_collector:
                        self._log_expr_and_key("eyebrow_down", "LOWERCASE", start_time,
                                            confidence=combined_change, threshold=-self.eyebrow_threshold)
                    
                    # Add to action history
                    processing_time = (time.time() - start_time) * 1000
                    self.add_action_to_history('eyebrow_lower', {
                        'action': 'lowercase_mode',
                        'change': combined_change,
                        'processing_time': processing_time
                    })
                    self.performance_metrics.successful_actions += 1
                    logger.info("🤨 Eyebrow lower → lowercase mode")
        
            # Update expression state
            self.expression_state.eyebrow_change = combined_change
            self.expression_state.eyebrow_raised = abs(combined_change) > self.eyebrow_threshold
            
            # Debug output
            if self.frame_count % (self.debug_output_interval // 2) == 0:
                logger.info(f"🤨 Brow change: {brow_change:.4f}, Forehead: {forehead_change:.4f}, Combined: {combined_change:.4f} (thresh: {self.eyebrow_threshold:.4f})")
                print(f"🤨 Eyebrow metrics - Combined: {combined_change:.4f} (need > {self.eyebrow_threshold:.4f})")
            
            # Detect eyebrow raise with debounce
            
        except Exception as e:
            logger.debug(f"Error in eyebrow detection: {e}")

    def detect_lip_bite(self, landmarks, now):
        """Enhanced lip bite detection with comprehensive state tracking"""
        start_time = time.time()
        
        try:
            # Upper and lower lip landmarks for bite detection
            upper_lip_center = landmarks[13]
            lower_lip_center = landmarks[14]
            upper_lip_inner = landmarks[12]
            lower_lip_inner = landmarks[15]
            
            # Calculate lip compression (bite indicator)
            lip_distance = abs(upper_lip_center.y - lower_lip_center.y)
            inner_lip_distance = abs(upper_lip_inner.y - lower_lip_inner.y)
            
            # Normalize by face width
            face_width = abs(landmarks[454].x - landmarks[234].x)
            normalized_lip_distance = lip_distance / (face_width + 1e-6)
            normalized_inner_distance = inner_lip_distance / (face_width + 1e-6)
            
            # Combined lip bite metric
            lip_bite_strength = 1.0 - (normalized_lip_distance + normalized_inner_distance) / 2
            
            # Update calibration data
            if self.calibration_data['lip_bite']['frames'] < 60:
                self.calibration_data['lip_bite']['samples'].append(lip_bite_strength)
                self.calibration_data['lip_bite']['frames'] += 1
                
                if self.calibration_data['lip_bite']['frames'] == 60:
                    baseline = sum(self.calibration_data['lip_bite']['samples']) / len(self.calibration_data['lip_bite']['samples'])
                    self.calibration_data['lip_bite']['baseline'] = baseline
                    logger.info(f"😬 Lip bite baseline established: {baseline:.4f}")
                    print("✅ Lip bite calibration complete! Try biting your lip to delete characters.")
                return

            if self.calibration_data['lip_bite']['baseline'] is None:
                return

            # Calculate change from baseline
            bite_change = lip_bite_strength - self.calibration_data['lip_bite']['baseline']
            
            # Update expression state
            self.expression_state.lip_bite_active = bite_change > self.lip_bite_threshold
            
            # Detect sustained lip bite
            is_biting = bite_change > self.lip_bite_threshold
            
            if is_biting:
                if self.lip_bite_start is None:
                    self.lip_bite_start = now
            else:
                if self.lip_bite_start and (now - self.lip_bite_start) >= self.lip_bite_duration:
                    if (now - self.lip_bite_last_action) > self.toggle_debounce:
                        self.lip_bite_last_action = now
                        
                        # Delete character action
                        if self.virtual_keyboard and self.virtual_keyboard.active:
                            self.virtual_keyboard.delete_character()
                        else:
                            try:
                                pyautogui.press('backspace')
                            except Exception:
                                pass
                        
                        processing_time = (time.time() - start_time) * 1000
                        self.add_action_to_history('lip_bite', {
                            'action': 'delete_character',
                            'strength': bite_change,
                            'duration': now - self.lip_bite_start,
                            'processing_time': processing_time
                        })
                        self.performance_metrics.successful_actions += 1
                        logger.info("😬 Lip bite → Delete character")
                self.lip_bite_start = None
                
        except Exception as e:
            logger.debug(f"Error in lip bite detection: {e}")

    def detect_lip_pucker(self, landmarks, now):
        """Enhanced lip pucker detection for punctuation insertion"""
        start_time = time.time()
        # Skip if smiling (prevents false positives)
        if self.expression_state.smile_active:
            return
        try:
            # Lip landmarks for pucker detection
            left_corner = landmarks[61]
            right_corner = landmarks[291]
            upper_lip = landmarks[13]
            lower_lip = landmarks[14]

            # Additional landmarks for better detection
            upper_outer = landmarks[0]  # Upper lip outer edge
            lower_outer = landmarks[17] # Lower lip outer edge
            
            # Calculate pucker metrics
            lip_width = abs(right_corner.x - left_corner.x)
            lip_height = abs(upper_lip.y - lower_lip.y)
            lip_protrusion = abs(upper_outer.y - lower_outer.y)
            # Normalize by face width
            face_width = abs(landmarks[454].x - landmarks[234].x)
            normalized_width = lip_width / (face_width + 1e-6)
            normalized_height = lip_height / (face_width + 1e-6)
            normalized_protrusion = lip_protrusion / (face_width + 1e-6)
            
            # Pucker strength (lips pushed forward and narrowed)
            pucker_strength = (0.15 - normalized_width) + normalized_protrusion
            
            # Update calibration data
            if self.calibration_data['lip_pucker']['frames'] < 60:
                self.calibration_data['lip_pucker']['samples'].append(pucker_strength)
                self.calibration_data['lip_pucker']['frames'] += 1
                
                if self.calibration_data['lip_pucker']['frames'] == 60:
                    baseline = sum(self.calibration_data['lip_pucker']['samples']) / len(self.calibration_data['lip_pucker']['samples'])
                    self.calibration_data['lip_pucker']['baseline'] = baseline
                    logger.info(f"💋 Lip pucker baseline established: {baseline:.4f}")
                    print("✅ Lip pucker calibration complete! Quick pucker = period, long pucker = comma.")
                return

            baseline = self.calibration_data['lip_pucker']['baseline']
            if baseline is None:
               return

            # Calculate change from baseline
            pucker_change = pucker_strength - baseline
            
            # Debug output to tune threshold
            if self.frame_count % 60 == 0:
               print(f"💋 Pucker: {pucker_change:.4f} (threshold: {self.pucker_threshold:.4f})")
            # Update expression state
            self.expression_state.lip_pucker_active = pucker_change > self.pucker_threshold
            
           
            # Detect sustained pucker
            if pucker_change > self.pucker_threshold:
                if self.pucker_start is None:
                    self.pucker_start = now
                    print(f"💋 Pucker started (strength: {pucker_change:.4f})")
            else:
                if self.pucker_start:
                    duration = now - self.pucker_start
                    self.pucker_start = None
                    if duration >= 0.3 and (now - self.pucker_last_action) > 0.8:
                        self.pucker_last_action = now

                        # Choose punctuation by duration
                        if duration >= 0.6:
                        # LONG PUCKER - Open symbols palette
                            if self.virtual_keyboard and self.virtual_keyboard.active:
                                self.virtual_keyboard.open_symbols_palette()
                                
                            if self.data_collector:
                                self._log_expr_and_key("lip_pucker", "symbols_palette", start_time,
                                            confidence=pucker_change, 
                                            threshold=self.pucker_threshold)
                            
                            logger.info("💋 Long pucker → Symbols palette")
                        else:
                            # SHORT PUCKER - Quick period
                            if self.virtual_keyboard and self.virtual_keyboard.active:
                                self.virtual_keyboard.insert_punctuation(".")
                                
                            if self.data_collector:
                                self._log_expr_and_key("lip_pucker", ".", start_time,
                                            confidence=pucker_change, 
                                            threshold=self.pucker_threshold)
                            
                            logger.info("💋 Short pucker → Insert '.'")
        except Exception as e:
            logger.debug(f"Error in lip pucker detection: {e}")

    def adjust_symbols_palette_sensitivity(self, threshold=None, cooldown=None, debounce=None):
        """Adjust symbols palette navigation sensitivity in real-time"""
        if self.virtual_keyboard and self.virtual_keyboard.symbols_palette_active:
            self.virtual_keyboard.update_symbols_palette_settings(threshold, cooldown, debounce)
            logger.info(f"🎯 Symbols palette sensitivity adjusted: threshold={threshold}, cooldown={cooldown}, debounce={debounce}")
        else:
            logger.info("🎯 Symbols palette not active - cannot adjust sensitivity")

    def process_face_tracking(self):
        """Enhanced face tracking with comprehensive monitoring"""
        # Mac-specific screen size detection
        self.screen_w, self.screen_h = pyautogui.size()
        
        with self.camera_context() as cam:
            while not self.stop_event.is_set():
                frame_start_time = time.time()
                
                ok, frame = cam.read()
                if not ok:
                    continue
                    
                # Mac camera optimization
                frame = cv2.flip(frame, 1)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Process with MediaPipe
                res = self.face_mesh.process(rgb)
                
                if res.multi_face_landmarks:
                    lm = res.multi_face_landmarks[0].landmark
                    now = time.time()
                    self.frame_count += 1
                    
                    with self.lock:
                        # Update performance metrics
                        self.update_performance_metrics()
                        self.update_calibration_progress()
                        
                        # Execute all detection algorithms
                        self.cursor_movement(lm)
                        self.head_nod_scrolling(lm[1].y)
                        self.enhanced_blink_detection(lm)
                        self.detect_mouth_opening(lm, now)
                        self.detect_eyebrow_raise(lm, now)
                        self.detect_smile(lm, now)
                        self.detect_lip_bite(lm, now)
                        self.detect_lip_pucker(lm, now)
                        
                        # Track frame timing
                        frame_time = time.time() - frame_start_time
                        self.frame_timing['intervals'].append(frame_time)
                        if len(self.frame_timing['intervals']) > 30:
                            self.frame_timing['intervals'].pop(0)
                        
                        # Update average processing time
                        if self.frame_timing['intervals']:
                            avg_time = sum(self.frame_timing['intervals']) / len(self.frame_timing['intervals'])
                            self.performance_metrics.average_latency = avg_time * 1000  # Convert to ms
                
                # Mac-specific: Check for escape key
                if cv2.waitKey(1) == 27:
                    break
                    
        cv2.destroyAllWindows()

    def get_comprehensive_status(self) -> Dict[str, Any]:
        """Get comprehensive system status for UI display"""
        return {
            'expression_state': {
                'smile_active': self.expression_state.smile_active,
                'smile_strength': self.expression_state.smile_strength,
                'eyebrow_raised': self.expression_state.eyebrow_raised,
                'eyebrow_change': self.expression_state.eyebrow_change,
                'wink_state': self.expression_state.wink_state.copy(),
                'mouth_open': self.expression_state.mouth_open,
                'mouth_aspect_ratio': self.expression_state.mouth_aspect_ratio,
                'lip_bite_active': self.expression_state.lip_bite_active,
                'lip_pucker_active': self.expression_state.lip_pucker_active,
                'blink_detected': self.expression_state.blink_detected
            },
            'calibration_progress': {
                'smile_progress': self.calibration_progress.smile_progress,
                'eyebrow_progress': self.calibration_progress.eyebrow_progress,
                'lip_bite_progress': self.calibration_progress.lip_bite_progress,
                'lip_pucker_progress': self.calibration_progress.lip_pucker_progress,
                'overall_complete': self.calibration_progress.overall_complete,
                'phase': self.calibration_progress.phase
            },
            'performance_metrics': {
                'total_detections': self.performance_metrics.total_detections,
                'successful_actions': self.performance_metrics.successful_actions,
                'false_positives': self.performance_metrics.false_positives,
                'average_latency': self.performance_metrics.average_latency,
                'expressions_per_minute': self.performance_metrics.expressions_per_minute,
                'accuracy_rate': (self.performance_metrics.successful_actions / 
                                max(self.performance_metrics.total_detections, 1)) * 100
            },
            'action_history': self.action_history.copy(),
            'settings_active': self.settings_manager is not None,
            'adjustment_mode': (self.settings_manager.adjustment_mode 
                              if self.settings_manager else False)
        }

    def show_current_settings(self):
        """Display comprehensive current settings"""
        if self.settings_manager:
            print(self.settings_manager.get_settings_summary())
        else:
            print("\n🎛️ CURRENT SETTINGS (Static Mode):")
            print("=" * 40)
            print(f"Sensitivity: {self.sensitivity:.3f}")
            print(f"Blink Threshold: {self.blink_threshold:.3f}")
            print(f"Smile Threshold: {self.smile_threshold:.3f}")
            print(f"Eyebrow Threshold: {self.eyebrow_threshold:.3f}")
            print(f"Lip Bite Threshold: {self.lip_bite_threshold:.3f}")
            print(f"Pucker Threshold: {self.pucker_threshold:.3f}")
            print("💡 Enable settings manager for dynamic adjustment")
            print("=" * 40)
    
    def _log_expr_and_key(self, expr: str, key: Optional[str], start_time: float,
                      confidence: float = 1.0, threshold: float = 0.0,
                      resulted_in_action: bool = True):
        dc = getattr(self, "data_collector", None)
        if not dc:
            return
        duration = max(0.0, time.time() - float(start_time))
        dc.log_expression(expr, confidence, threshold, duration, resulted_in_action)
        if key:
            dc.log_keystroke(key, expr, duration, confidence)


    def start(self):
        """Start enhanced face tracking with comprehensive monitoring"""
        if not self.face_thread:
            self.stop_event.clear()
            self.face_thread = Thread(target=self.process_face_tracking, daemon=True)
            self.face_thread.start()
            logger.info("Enhanced face tracking started with comprehensive features")

    def stop(self):
        """Stop face tracking and save settings"""
        self.stop_event.set()
        if self.face_thread:
            self.face_thread.join()
        
        # Save settings if manager is available
        if self.settings_manager:
            self.settings_manager.save_settings()
            self.settings_manager.stop_keyboard_listener()
            
        logger.info("Enhanced face tracking stopped")

    def __del__(self):
        """Cleanup when controller is destroyed"""
        self.stop()

if __name__ == '__main__':
    # Enhanced initialization with comprehensive features
    fc = FaceController()
    try:
        fc.start()
        print("\n🚀 Enhanced Face Controller Running")
        print("🎯 All expressions enabled: Smile, Eyebrow, Lip Bite, Pucker, Winks")
        print("📊 Performance monitoring active")
        print("🎛️ Settings management enabled")
        fc.show_current_settings()
        
        # Show real-time status updates
        last_status_time = 0
        while True:
            current_time = time.time()
            if current_time - last_status_time > 10:  # Every 10 seconds
                status = fc.get_comprehensive_status()
                print(f"\n📊 Status - Detections: {status['performance_metrics']['total_detections']}, "
                      f"Success Rate: {status['performance_metrics']['accuracy_rate']:.1f}%, "
                      f"Avg Latency: {status['performance_metrics']['average_latency']:.1f}ms")
                last_status_time = current_time
            
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down enhanced face controller...")
        fc.stop()