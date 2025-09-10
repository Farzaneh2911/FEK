import json
import os
import logging
import threading
from typing import Dict, Any, Callable, Optional
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from builtins import open

# Mac-specific keyboard handling
try:
    # Use pynput for cross-platform keyboard support (better for Mac)
    from pynput import keyboard
    from pynput.keyboard import Key, KeyCode
    MAC_KEYBOARD_AVAILABLE = True
except ImportError:
    try:
        # Fallback to keyboard if pynput not available
        import keyboard
        MAC_KEYBOARD_AVAILABLE = False
    except ImportError:
        MAC_KEYBOARD_AVAILABLE = False
        logging.warning("No keyboard library available. Settings adjustment disabled.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class FaceControlSettings:
    """Enhanced data class containing all face control parameters"""
    # Head movement settings
    sensitivity: float = 2.7
    movement_range: float = 0.8
    safe_margin: float = 0.1
    smoothing_window_size: int = 5
    
    # Blink detection settings
    blink_threshold: float = 0.032
    blink_duration_threshold: float = 0.1
    click_interval: float = 1.0
    
    # Head nod settings
    nod_threshold: float = 0.035
    scroll_amount: int = 3
    
    # Mouth opening settings
    mouth_open_threshold: float = 0.5
    mouth_open_duration: float = 1.0
    
    # Expression detection settings
    smile_threshold: float = 0.08
    smile_duration: float = 0.8
    lip_bite_threshold: float = 0.05
    lip_bite_duration: float = 0.5
    pucker_threshold: float = 0.03
    pucker_short_duration: float = 0.3
    pucker_long_duration: float = 1.2
    
    # Eyebrow detection settings
    eyebrow_threshold: float = 0.008
    eyebrow_debounce: float = 0.6
    
    # General settings
    toggle_debounce: float = 1.0
    debug_output_interval: int = 90
    
    # Mac-specific settings
    mac_accessibility_enabled: bool = True
    mac_reduce_motion: bool = False
    mac_high_contrast: bool = False

class SettingsManager:
    """Settings manager with Mac support and comprehensive features"""

    def __init__(self, config_file: str = "face_control_config.json"):
        self.config_file = Path(config_file)
        self.settings = FaceControlSettings()
        self.adjustment_mode = False
        self.callbacks: Dict[str, list] = {}
        self.keyboard_listener_active = False
        self.listener_thread = None
        self.listener = None
        self.last_adjustment_time = 0
        self.adjustment_display_duration = 3.0
        
        # Mac-specific detection
        self.is_mac = os.sys.platform == 'darwin'
        self.keyboard_available = MAC_KEYBOARD_AVAILABLE
        
        # Enhanced adjustment tracking
        self.adjustment_history = []
        self.max_history = 100
        self.current_adjustment_category = None
        
        # Load saved settings
        self.load_settings()
        
        # Start keyboard listener if available
        if self.keyboard_available:
            self.start_keyboard_listener()
        else:
            logger.warning("Keyboard listener not available - settings adjustment disabled")
        
        logger.info(f"Enhanced SettingsManager initialized (Mac: {self.is_mac})")

    def register_callback(self, setting_name: str, callback: Callable[[str, Any], None]):
        """Register a callback for when a specific setting changes"""
        if setting_name not in self.callbacks:
            self.callbacks[setting_name] = []
        self.callbacks[setting_name].append(callback)

    def _notify_callbacks(self, setting_name: str, new_value: Any):
        """Notify all registered callbacks of a setting change"""
        if setting_name in self.callbacks:
            for callback in self.callbacks[setting_name]:
                try:
                    callback(setting_name, new_value)
                except Exception as e:
                    logger.error(f"Error in callback for {setting_name}: {e}")

    def get_setting(self, name: str) -> Any:
        """Get a setting value by name"""
        return getattr(self.settings, name, None)

    def set_setting(self, name: str, value: Any, notify: bool = True) -> bool:
        """Set a setting value by name with enhanced validation"""
        if not hasattr(self.settings, name):
            logger.warning(f"Unknown setting: {name}")
            return False
            
        # Enhanced validation with Mac-specific considerations
        if not self._validate_setting(name, value):
            logger.warning(f"Invalid value {value} for setting {name}")
            return False
            
        old_value = getattr(self.settings, name)
        setattr(self.settings, name, value)
        
        # Track adjustment history
        if old_value != value:
            adjustment_entry = {
                'timestamp': time.time(),
                'setting': name,
                'old_value': old_value,
                'new_value': value,
                'category': self._get_setting_category(name)
            }
            self.adjustment_history.append(adjustment_entry)
            if len(self.adjustment_history) > self.max_history:
                self.adjustment_history.pop(0)
        
        if notify and old_value != value:
            self._notify_callbacks(name, value)
            logger.info(f"Setting {name} changed: {old_value:.3f} → {value:.3f}")
            self.last_adjustment_time = time.time()
            
        return True

    def _get_setting_category(self, name: str) -> str:
        """Get the category of a setting for better organization"""
        categories = {
            'head_movement': ['sensitivity', 'movement_range', 'safe_margin', 'smoothing_window_size'],
            'blink_detection': ['blink_threshold', 'blink_duration_threshold', 'click_interval'],
            'head_nod': ['nod_threshold', 'scroll_amount'],
            'mouth_opening': ['mouth_open_threshold', 'mouth_open_duration'],
            'expressions': ['smile_threshold', 'smile_duration', 'lip_bite_threshold', 'lip_bite_duration',
                          'pucker_threshold', 'pucker_short_duration', 'pucker_long_duration'],
            'eyebrow': ['eyebrow_threshold', 'eyebrow_debounce'],
            'general': ['toggle_debounce', 'debug_output_interval'],
            'mac_specific': ['mac_accessibility_enabled', 'mac_reduce_motion', 'mac_high_contrast']
        }
        
        for category, settings_list in categories.items():
            if name in settings_list:
                return category
        return 'unknown'

    def _validate_setting(self, name: str, value: Any) -> bool:
        """Enhanced validation with Mac-specific considerations"""
        validation_rules = {
            'sensitivity': (0.1, 10.0),
            'movement_range': (0.1, 2.0),
            'safe_margin': (0.0, 1.0),
            'smoothing_window_size': (1, 20),
            'blink_threshold': (0.01, 0.1),
            'blink_duration_threshold': (0.05, 1.0),
            'click_interval': (0.1, 5.0),
            'nod_threshold': (0.01, 0.1),
            'scroll_amount': (1, 10),
            'mouth_open_threshold': (0.1, 1.0),
            'mouth_open_duration': (0.1, 3.0),
            'smile_threshold': (0.005, 0.15),
            'smile_duration': (0.1, 2.0),
            'lip_bite_threshold': (0.01, 0.2),
            'lip_bite_duration': (0.1, 2.0),
            'pucker_threshold': (0.005, 0.1),
            'pucker_short_duration': (0.1, 1.0),
            'pucker_long_duration': (0.5, 2.0),
            'eyebrow_threshold': (0.001, 0.05),
            'eyebrow_debounce': (0.1, 2.0),
            'toggle_debounce': (0.1, 3.0),
            'debug_output_interval': (30, 300)
        }
        
        # Boolean settings for Mac-specific features
        boolean_settings = ['mac_accessibility_enabled', 'mac_reduce_motion', 'mac_high_contrast']
        
        if name in boolean_settings:
            return isinstance(value, bool)
        elif name in validation_rules:
            min_val, max_val = validation_rules[name]
            return min_val <= value <= max_val
        return True

    def adjust_setting(self, name: str, delta: float, step_size: float = 0.1) -> bool:
        """Adjust a setting by a delta amount with enhanced feedback"""
        current_value = self.get_setting(name)
        if current_value is None:
            return False
            
        if isinstance(current_value, bool):
            # Toggle boolean values
            new_value = not current_value
        elif isinstance(current_value, int):
            new_value = current_value + int(delta * step_size * 10)
        else:
            new_value = current_value + (delta * step_size)
            
        success = self.set_setting(name, new_value)
        
        if success:
            # Mac-specific feedback (could trigger system notification)
            if self.is_mac and hasattr(self, '_show_mac_notification'):
                self._show_mac_notification(name, new_value)
        
        return success

    def start_keyboard_listener(self):
        """Start the keyboard listener with Mac-optimized shortcuts"""
        if self.keyboard_listener_active or not self.keyboard_available:
            return
            
        self.keyboard_listener_active = True
        
        if MAC_KEYBOARD_AVAILABLE:
            # Use pynput for better Mac support
            self.listener_thread = threading.Thread(target=self._pynput_keyboard_listener, daemon=True)
        else:
            # Fallback to keyboard library
            self.listener_thread = threading.Thread(target=self._keyboard_listener, daemon=True)
            
        self.listener_thread.start()
        logger.info("Enhanced keyboard listener started")

    def stop_keyboard_listener(self):
        """Stop the keyboard listener"""
        self.keyboard_listener_active = False
        
        if self.listener:
            try:
                self.listener.stop()
            except:
                pass
        
        if self.listener_thread:
            self.listener_thread.join(timeout=1.0)
        logger.info("Enhanced keyboard listener stopped")

    def _pynput_keyboard_listener(self):
        """Mac-optimized keyboard listener using pynput"""
        current_keys = set()
        
        def on_press(key):
            current_keys.add(key)
            self._handle_key_combination(current_keys)
        
        def on_release(key):
            current_keys.discard(key)
            
            # Mac-specific: Command+Q to quit adjustment mode
            if key == keyboard.Key.cmd and Key.cmd in current_keys:
                if hasattr(key, 'char') and key.char == 'q':
                    self._toggle_adjustment_mode()
        
        try:
            with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
                self.listener = listener
                while self.keyboard_listener_active:
                    time.sleep(0.1)
        except Exception as e:
            logger.error(f"Keyboard listener error: {e}")

    def _handle_key_combination(self, keys):
        """Handle key combinations with Mac-specific modifiers"""
        if not self.keyboard_listener_active:
            return
            
        # Convert keys to string representation for easier handling
        key_names = []
        has_cmd = False
        has_option = False
        has_control = False
        has_shift = False
        
        for key in keys:
            if key == keyboard.Key.cmd:
                has_cmd = True
            elif key == keyboard.Key.alt:  # Option key on Mac
                has_option = True
            elif key == keyboard.Key.ctrl:
                has_control = True
            elif key == keyboard.Key.shift:
                has_shift = True
            elif hasattr(key, 'char') and key.char:
                key_names.append(key.char.lower())
            elif hasattr(key, 'name'):
                key_names.append(key.name.lower())
        
        # Mac-specific shortcuts (using Command key)
        if has_cmd and 'space' in key_names:
            self._toggle_adjustment_mode()
        elif self.adjustment_mode:
            # Arrow keys for primary adjustments
            if 'up' in key_names:
                self._adjust_if_active('sensitivity', 1)
            elif 'down' in key_names:
                self._adjust_if_active('sensitivity', -1)
            elif 'right' in key_names:
                self._adjust_if_active('blink_threshold', 1)
            elif 'left' in key_names:
                self._adjust_if_active('blink_threshold', -1)
            
            # Number keys for quick setting selection
            elif '1' in key_names:
                self.current_adjustment_category = 'expressions'
                print("🎯 Expression settings active (smile, lip bite, pucker)")
            elif '2' in key_names:
                self.current_adjustment_category = 'head_movement'
                print("👤 Head movement settings active (sensitivity, range)")
            elif '3' in key_names:
                self.current_adjustment_category = 'blink_detection'
                print("👁️ Blink detection settings active (threshold, duration)")

    def _keyboard_listener(self):
        """Fallback keyboard listener (non-Mac systems)"""
        if not MAC_KEYBOARD_AVAILABLE:
            return
            
        # Define keyboard shortcuts for non-Mac systems
        shortcuts = {
            # Caps Lock toggles adjustment mode
            'caps lock': lambda: self._toggle_adjustment_mode(),
            
            # Basic adjustments
            'up': lambda: self._adjust_if_active('sensitivity', 1),
            'down': lambda: self._adjust_if_active('sensitivity', -1),
            'right': lambda: self._adjust_if_active('blink_threshold', 1),
            'left': lambda: self._adjust_if_active('blink_threshold', -1),
            
            # Function key adjustments
            'f1': lambda: self._adjust_if_active('nod_threshold', -1),
            'f2': lambda: self._adjust_if_active('nod_threshold', 1),
            'f3': lambda: self._adjust_if_active('movement_range', -1),
            'f4': lambda: self._adjust_if_active('movement_range', 1),
            'f5': lambda: self._adjust_if_active('smile_threshold', -1),
            'f6': lambda: self._adjust_if_active('smile_threshold', 1),
            'f7': lambda: self._adjust_if_active('eyebrow_threshold', -1),
            'f8': lambda: self._adjust_if_active('eyebrow_threshold', 1),
            
            # Ctrl combinations for advanced settings
            'ctrl+f1': lambda: self._adjust_if_active('lip_bite_threshold', -1),
            'ctrl+f2': lambda: self._adjust_if_active('lip_bite_threshold', 1),
            'ctrl+f3': lambda: self._adjust_if_active('pucker_threshold', -1),
            'ctrl+f4': lambda: self._adjust_if_active('pucker_threshold', 1),
            'ctrl+f5': lambda: self._adjust_if_active('smile_duration', -1),
            'ctrl+f6': lambda: self._adjust_if_active('smile_duration', 1),
        }
        
        # Register all shortcuts
        for key_combo, callback in shortcuts.items():
            try:
                keyboard.add_hotkey(key_combo, callback)
            except Exception as e:
                logger.warning(f"Could not register hotkey {key_combo}: {e}")
        
        # Keep the listener running
        while self.keyboard_listener_active:
            time.sleep(0.1)
        
        # Cleanup
        keyboard.unhook_all()

    def _toggle_adjustment_mode(self):
        """Toggle adjustment mode with enhanced feedback"""
        self.adjustment_mode = not self.adjustment_mode
        mode_text = "ENABLED" if self.adjustment_mode else "DISABLED"
        
        print(f"\n🎛️ ADJUSTMENT MODE {mode_text}")
        if self.adjustment_mode:
            if self.is_mac:
                print("🍎 Mac shortcuts active:")
                print("   Cmd+Space: Toggle adjustment mode")
                print("   Arrow keys: Adjust sensitivity/blink threshold")
                print("   Number keys: Select setting categories")
            else:
                print("💻 PC shortcuts active:")
                print("   Caps Lock: Toggle adjustment mode")
                print("   Arrow keys, F-keys: Adjust settings")
            self._show_enhanced_help()
        else:
            print("⚙️ Settings locked. Use toggle shortcut to re-enable adjustments.")
            
        logger.info(f"Enhanced adjustment mode: {mode_text}")

    def _adjust_if_active(self, setting_name: str, direction: int):
        """Adjust a setting only if adjustment mode is active"""
        if not self.adjustment_mode:
            return
            
        # Enhanced step sizes with Mac-specific optimizations
        step_sizes = {
            'sensitivity': 0.1,
            'movement_range': 0.05,
            'safe_margin': 0.02,
            'blink_threshold': 0.002,
            'blink_duration_threshold': 0.02,
            'click_interval': 0.1,
            'nod_threshold': 0.002,
            'scroll_amount': 1,
            'mouth_open_threshold': 0.02,
            'mouth_open_duration': 0.1,
            'smile_threshold': 0.005,  # Smaller steps for more precision
            'smile_duration': 0.1,
            'lip_bite_threshold': 0.005,
            'lip_bite_duration': 0.1,
            'pucker_threshold': 0.002,
            'pucker_short_duration': 0.05,
            'pucker_long_duration': 0.1,
            'eyebrow_threshold': 0.001,
            'eyebrow_debounce': 0.1,
            'toggle_debounce': 0.1,
            'smoothing_window_size': 1,
            'debug_output_interval': 30
        }
        
        # Mac-specific: Smaller adjustments for better control
        if self.is_mac:
            for key in step_sizes:
                if not isinstance(step_sizes[key], int):
                    step_sizes[key] *= 0.8  # 20% smaller steps on Mac
        
        step_size = step_sizes.get(setting_name, 0.01)
        success = self.adjust_setting(setting_name, direction, step_size)
        
        if success:
            # Enhanced feedback with category information
            current_value = self.get_setting(setting_name)
            category = self._get_setting_category(setting_name)
            
            print(f"🎯 {category.replace('_', ' ').title()}: {setting_name} = {current_value:.3f}")
            
            # Show helpful context
            if setting_name == 'smile_threshold':
                print(f"   💡 Lower = easier smile detection, Higher = more intentional")
            elif setting_name == 'eyebrow_threshold':
                print(f"   💡 Lower = easier eyebrow detection, Higher = more deliberate")

    def _show_enhanced_help(self):
        """Show enhanced help with Mac-specific information"""
        print("\n📖 ENHANCED QUICK REFERENCE:")
        
        if self.is_mac:
            print("🍎 MAC SHORTCUTS:")
            print("   Cmd+Space     → Toggle adjustment mode")
            print("   ↑/↓ Arrow    → Sensitivity")
            print("   ←/→ Arrow    → Blink Threshold")
            print("   Number 1     → Expression Settings")
            print("   Number 2     → Head Movement")
            print("   Number 3     → Blink Detection")
        else:
            print("💻 PC SHORTCUTS:")
            print("   Caps Lock     → Toggle adjustment mode")
            print("   ↑/↓ Arrow    → Sensitivity")
            print("   ←/→ Arrow    → Blink Threshold")
            print("   F1/F2        → Nod Threshold")
            print("   F5/F6        → Smile Threshold")
            print("   Ctrl+F1/F2   → Lip Bite Threshold")
        
        print("\n🎨 SETTING CATEGORIES:")
        print("   Expression   → Smile, Lip Bite, Pucker detection")
        print("   Head Movement → Cursor control sensitivity")
        print("   Blink Detection → Eye blink recognition")
        print("   Advanced     → Timing and debounce settings")
        print()

    def get_adjustment_status(self) -> dict:
        """Get enhanced adjustment status for UI display"""
        recent_adjustments = [
            adj for adj in self.adjustment_history 
            if time.time() - adj['timestamp'] < self.adjustment_display_duration
        ]
        
        return {
            'adjustment_mode': self.adjustment_mode,
            'last_adjustment_time': self.last_adjustment_time,
            'should_show_overlay': (time.time() - self.last_adjustment_time) < self.adjustment_display_duration,
            'current_category': self.current_adjustment_category,
            'recent_adjustments': recent_adjustments,
            'total_adjustments': len(self.adjustment_history),
            'mac_optimized': self.is_mac,
            'keyboard_available': self.keyboard_available
        }

    def get_performance_optimized_settings(self) -> dict:
        """Get Mac-optimized settings for better performance"""
        mac_optimizations = {}
        
        if self.is_mac:
            # Mac-specific optimizations
            mac_optimizations = {
                'reduced_motion_mode': self.settings.mac_reduce_motion,
                'high_contrast_mode': self.settings.mac_high_contrast,
                'accessibility_enabled': self.settings.mac_accessibility_enabled,
                'optimized_thresholds': {
                    'blink_threshold': self.settings.blink_threshold * 0.9,  # Slightly more sensitive
                    'smile_threshold': self.settings.smile_threshold * 1.1   # Slightly less sensitive
                }
            }
        
        return {
            'current_settings': asdict(self.settings),
            'mac_optimizations': mac_optimizations,
            'adjustment_history_summary': {
                'total_adjustments': len(self.adjustment_history),
                'most_adjusted_setting': self._get_most_adjusted_setting(),
                'average_adjustment_frequency': self._get_adjustment_frequency()
            }
        }

    def _get_most_adjusted_setting(self) -> str:
        """Get the setting that has been adjusted most frequently"""
        if not self.adjustment_history:
            return "none"
            
        setting_counts = {}
        for adj in self.adjustment_history:
            setting = adj['setting']
            setting_counts[setting] = setting_counts.get(setting, 0) + 1
        
        return max(setting_counts, key=setting_counts.get)

    def _get_adjustment_frequency(self) -> float:
        """Calculate average adjustment frequency (adjustments per minute)"""
        if len(self.adjustment_history) < 2:
            return 0.0
            
        time_span = self.adjustment_history[-1]['timestamp'] - self.adjustment_history[0]['timestamp']
        if time_span <= 0:
            return 0.0
            
        return (len(self.adjustment_history) / time_span) * 60  # Per minute

    def load_settings(self) -> bool:
        """Load settings with Mac-specific defaults"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                
                # Update settings from loaded data
                for key, value in data.items():
                    if hasattr(self.settings, key):
                        setattr(self.settings, key, value)
                
                # Apply Mac-specific adjustments if needed
                if self.is_mac and not hasattr(data, 'mac_accessibility_enabled'):
                    self._apply_mac_defaults()
                
                logger.info(f"Enhanced settings loaded from {self.config_file}")
                return True
            else:
                if self.is_mac:
                    self._apply_mac_defaults()
                logger.info("No config file found, using enhanced defaults")
                return False
        except Exception as e:
            logger.error(f"Error loading settings: {e}")
            return False

    def _apply_mac_defaults(self):
        """Apply Mac-specific default settings"""
        if self.is_mac:
            # Slightly adjust thresholds for Mac cameras/lighting
            self.settings.blink_threshold *= 0.95
            self.settings.smile_threshold *= 1.05
            self.settings.eyebrow_threshold *= 0.9
            
            # Enable Mac-specific features
            self.settings.mac_accessibility_enabled = True
            logger.info("Applied Mac-specific default adjustments")

    def save_settings(self) -> bool:
        """Save settings with enhanced metadata"""
        try:
            data = asdict(self.settings)
            
            # Add metadata
            metadata = {
                'last_saved': time.time(),
                'platform': 'darwin' if self.is_mac else os.sys.platform,
                'total_adjustments': len(self.adjustment_history),
                'version': '2.0-enhanced'
            }
            data['_metadata'] = metadata
            
            with open(self.config_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Enhanced settings saved to {self.config_file}")
            return True
        except Exception as e:
            logger.error(f"Error saving enhanced settings: {e}")
            return False

    def get_settings_summary(self) -> str:
        """Get a comprehensive formatted summary of current settings"""
        summary = "\n🎛️ ENHANCED SETTINGS SUMMARY:\n"
        summary += "=" * 50 + "\n"
        
        # Platform information
        platform_info = "🍎 macOS Optimized" if self.is_mac else "💻 Windows/Linux"
        summary += f"\n🖥️ Platform: {platform_info}\n"
        
        if self.is_mac:
            summary += f"   Accessibility: {'✅ Enabled' if self.settings.mac_accessibility_enabled else '❌ Disabled'}\n"
            summary += f"   Reduce Motion: {'✅ On' if self.settings.mac_reduce_motion else '❌ Off'}\n"
        
        categories = {
            "🎭 Expression Detection": {
                'smile_threshold': 'Smile sensitivity',
                'smile_duration': 'Smile hold time',
                'lip_bite_threshold': 'Lip bite sensitivity', 
                'lip_bite_duration': 'Lip bite hold time',
                'pucker_threshold': 'Pucker sensitivity',
                'pucker_short_duration': 'Quick pucker time',
                'pucker_long_duration': 'Long pucker time'
            },
            "👤 Head & Eye Control": {
                'sensitivity': 'Cursor sensitivity',
                'movement_range': 'Movement range',
                'blink_threshold': 'Blink sensitivity',
                'blink_duration_threshold': 'Blink hold time',
                'eyebrow_threshold': 'Eyebrow sensitivity',
                'eyebrow_debounce': 'Eyebrow delay'
            },
            "🔄 System Behavior": {
                'nod_threshold': 'Head nod sensitivity',
                'scroll_amount': 'Scroll distance',
                'mouth_open_threshold': 'Mouth open sensitivity',
                'mouth_open_duration': 'Mouth hold time',
                'toggle_debounce': 'Action delay',
                'debug_output_interval': 'Debug frequency'
            }
        }
        
        for category, settings_dict in categories.items():
            summary += f"\n{category}:\n"
            for setting_name, description in settings_dict.items():
                if hasattr(self.settings, setting_name):
                    value = getattr(self.settings, setting_name)
                    if isinstance(value, float):
                        summary += f"   {description}: {value:.3f}\n"
                    else:
                        summary += f"   {description}: {value}\n"
        
        # Adjustment statistics
        if self.adjustment_history:
            summary += f"\n📊 Adjustment Statistics:\n"
            summary += f"   Total adjustments: {len(self.adjustment_history)}\n"
            summary += f"   Most adjusted: {self._get_most_adjusted_setting()}\n"
            summary += f"   Frequency: {self._get_adjustment_frequency():.1f}/min\n"
        
        summary += f"\n⚙️ Keyboard shortcuts: {'✅ Available' if self.keyboard_available else '❌ Unavailable'}\n"
        summary += f"🔧 Adjustment mode: {'🟢 Active' if self.adjustment_mode else '🔴 Inactive'}\n"
        
        return summary

    def export_settings(self, filename: str) -> bool:
        """Export settings with enhanced format"""
        try:
            export_data = {
                'settings': asdict(self.settings),
                'metadata': {
                    'export_time': time.time(),
                    'platform': 'darwin' if self.is_mac else os.sys.platform,
                    'version': '2.0-enhanced',
                    'adjustment_history': self.adjustment_history[-50:],  # Last 50 adjustments
                    'performance_profile': self.get_performance_optimized_settings()
                }
            }
            
            with open(filename, 'w') as f:
                json.dump(export_data, f, indent=2)
            logger.info(f"Enhanced settings exported to {filename}")
            return True
        except Exception as e:
            logger.error(f"Error exporting enhanced settings: {e}")
            return False

    def import_settings(self, filename: str) -> bool:
        """Import settings with validation and platform adjustment"""
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            
            # Handle both old and new format
            if 'settings' in data:
                settings_data = data['settings']
                metadata = data.get('metadata', {})
            else:
                settings_data = data
                metadata = {}
            
            # Import settings with validation
            for key, value in settings_data.items():
                if key.startswith('_'):  # Skip metadata keys
                    continue
                if hasattr(self.settings, key) and self._validate_setting(key, value):
                    setattr(self.settings, key, value)
            
            # Apply platform-specific adjustments if needed
            source_platform = metadata.get('platform')
            if source_platform and source_platform != ('darwin' if self.is_mac else os.sys.platform):
                self._adjust_for_platform_differences(source_platform)
            
            logger.info(f"Enhanced settings imported from {filename}")
            print(f"✅ Settings imported successfully")
            if source_platform:
                print(f"🔄 Adjusted for platform difference: {source_platform} → {'macOS' if self.is_mac else 'other'}")
            
            return True
        except Exception as e:
            logger.error(f"Error importing enhanced settings: {e}")
            return False

    def _adjust_for_platform_differences(self, source_platform: str):
        """Adjust settings when importing from a different platform"""
        if source_platform == 'darwin' and not self.is_mac:
            # Mac → PC: Increase thresholds slightly
            self.settings.blink_threshold *= 1.05
            self.settings.smile_threshold *= 0.95
            logger.info("Adjusted settings for Mac → PC import")
        elif source_platform != 'darwin' and self.is_mac:
            # PC → Mac: Decrease thresholds slightly
            self.settings.blink_threshold *= 0.95
            self.settings.smile_threshold *= 1.05
            self._apply_mac_defaults()
            logger.info("Adjusted settings for PC → Mac import")

    def reset_to_defaults(self):
        """Reset all settings to enhanced defaults"""
        self.settings = FaceControlSettings()
        if self.is_mac:
            self._apply_mac_defaults()
        
        self.adjustment_history.clear()
        logger.info("Settings reset to enhanced defaults")
        print("🔄 All settings reset to enhanced default values")
        if self.is_mac:
            print("🍎 Mac-specific optimizations applied")

    def __del__(self):
        """Enhanced cleanup when object is destroyed"""
        self.stop_keyboard_listener()
        self.save_settings()


# Convenience functions for easy integration
def create_settings_manager(config_file: str = "face_control_config.json") -> SettingsManager:
    """Create and return a settings manager"""
    return SettingsManager(config_file)

def get_default_settings() -> FaceControlSettings:
    """Get default settings"""
    return FaceControlSettings()


if __name__ == "__main__":
    # Test the settings manager
    print("🚀 Testing Settings Manager...")

    manager = SettingsManager("test_enhanced_config.json")

    # Show current settings
    print(manager.get_settings_summary())
    
    # Test adjustment mode
    if manager.keyboard_available:
        print(f"\n💡 Press {'Cmd+Space' if manager.is_mac else 'CAPS LOCK'} to test adjustment mode")
        print("   Then try arrow keys to adjust settings")
        print("   Press Ctrl+C to exit")
    else:
        print("\n⚠️  Keyboard shortcuts not available")
        print("   Manual testing mode - settings manager initialized")
    
    try:
        test_counter = 0
        while True:
            time.sleep(1)
            test_counter += 1
            
            # Show periodic status updates
            if test_counter % 10 == 0:
                status = manager.get_adjustment_status()
                print(f"\n📊 Status Update - Adjustments: {status['total_adjustments']}, "
                      f"Mode: {'🟢' if status['adjustment_mode'] else '🔴'}, "
                      f"Platform: {'🍎 Mac' if manager.is_mac else '💻 Other'}")
            
    except KeyboardInterrupt:
        print("\n👋 Shutting down enhanced settings manager...")
        manager.stop_keyboard_listener()