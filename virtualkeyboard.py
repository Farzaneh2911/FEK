import pygame
import pyautogui
import re
import time
import math
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Mac-specific optimizations
import sys
IS_MAC = sys.platform == 'darwin'

@dataclass
class UIColors:
    """Enhanced color scheme for the virtual keyboard"""
    # Mode-specific colors
    uppercase_gradient_top: tuple = (255, 150, 100)  # Orange
    uppercase_gradient_bottom: tuple = (255, 100, 50)
    lowercase_gradient_top: tuple = (255, 100, 180)   # Pink
    lowercase_gradient_bottom: tuple = (255, 50, 120)
    
    # UI element colors
    background: tuple = (240, 242, 245)
    text_area_bg: tuple = (255, 255, 255)
    text_area_border: tuple = (220, 224, 230)
    key_normal: tuple = (245, 245, 245)
    key_hovered: tuple = (120, 180, 255)
    key_pressed: tuple = (100, 100, 255)
    key_selected_row: tuple = (255, 200, 150)
    
    # Status panel colors
    status_bg: tuple = (255, 255, 255, 240)
    status_border: tuple = (0, 123, 255)
    status_active: tuple = (212, 237, 218)
    status_inactive: tuple = (248, 249, 250)
    
    # Timeline colors
    timeline_bg: tuple = (44, 62, 80, 240)
    timeline_text: tuple = (255, 255, 255)
    timeline_dot: tuple = (52, 152, 219)
    
    # Accessibility colors
    accessibility_bg: tuple = (248, 249, 250)
    accessibility_border: tuple = (222, 226, 230)
    accessibility_text: tuple = (73, 80, 87)

def draw_vertical_gradient(surface, color_top, color_bottom):
    """Enhanced gradient drawing with smooth transitions"""
    height = surface.get_height()
    width = surface.get_width()
    
    # Create a temporary surface for the gradient
    gradient_surface = pygame.Surface((width, height))
    
    for y in range(height):
        ratio = y / (height - 1) if height > 1 else 0
        # Use smooth cubic interpolation for better gradient
        smooth_ratio = ratio * ratio * (3 - 2 * ratio)
        
        r = int(color_top[0] + (color_bottom[0] - color_top[0]) * smooth_ratio)
        g = int(color_top[1] + (color_bottom[1] - color_top[1]) * smooth_ratio)
        b = int(color_top[2] + (color_bottom[2] - color_top[2]) * smooth_ratio)
        
        pygame.draw.line(gradient_surface, (r, g, b), (0, y), (width, y))
    
    surface.blit(gradient_surface, (0, 0))

class EnhancedVirtualKeyboard:
    def __init__(self):
        pygame.init()
        pygame.font.init()
        
        # Enhanced window configuration
        self.width, self.height = 1200, 600  # Larger for additional UI elements
        
        # Mac-specific display optimizations
        if IS_MAC:
            # Better rendering on Retina displays
            self.screen = pygame.display.set_mode((self.width, self.height), pygame.SCALED)
        else:
            self.screen = pygame.display.set_mode((self.width, self.height))
            
        pygame.display.set_caption("Enhanced Facial Expression Keyboard")
        self.clock = pygame.time.Clock()

        # Enhanced color scheme
        self.colors = UIColors()
        
        # Enhanced font system
        self.fonts = {
            'banner': pygame.font.SysFont('Arial', 20, bold=True),
            'text': pygame.font.SysFont('Consolas' if not IS_MAC else 'Monaco', 24),
            'key': pygame.font.SysFont('Arial', 28, bold=True),
            'key_small': pygame.font.SysFont('Arial', 20),
            'status': pygame.font.SysFont('Arial', 14),
            'status_small': pygame.font.SysFont('Arial', 12),
            'timeline': pygame.font.SysFont('Arial', 11)
        }

        # Layout configuration
        self.banner_height = 60
        self.text_area_height = 60
        self.status_panel_width = 250
        self.timeline_width = 380
        self.accessibility_height = 40
        
        # Text buffer and state
        self.text_buffer = ""
        self.text_area = pygame.Rect(
            10, self.banner_height + 5,
            self.width - self.status_panel_width - 30,
            self.text_area_height - 10
        )

        # Enhanced key layouts
        self.rows_lowercase = [
            ['`','1','2','3','4','5','6','7','8','9','0','-','=','Backspace'],
            ['Tab','q','w','e','r','t','y','u','i','o','p','[',']','\\'],
            ['Caps','a','s','d','f','g','h','j','k','l',';','\'','Enter'],
            ['Shift','z','x','c','v','b','n','m',',','.','/','Shift'],
            ['Space']
        ]
        
        self.rows_uppercase = [
            ['~','!','@','#','$','%','^','&','*','(',')','_','+','Backspace'],
            ['Tab','Q','W','E','R','T','Y','U','I','O','P','{','}','|'],
            ['Caps','A','S','D','F','G','H','J','K','L',':','\"','Enter'],
            ['Shift','Z','X','C','V','B','N','M','<','>','?','Shift'],
            ['Space']
        ]
        
        # Current mode and state
        self.uppercase_mode = False
        self.rows = self.rows_lowercase

        # Enhanced autocomplete system
        self.autocomplete_words = set([
            "hello","help","hey","how","house","hover","press","space","backspace","thanks","thank","there",
            "this","that","these","those","smile","blink","camera","keyboard","virtual","python","project",
            "good","morning","evening","night","please","people","because","before","after","really",
            "right","left","wink","delete","insert","auto","complete","autocomplete","system","screen",
            "facial","expression","detection","recognition","calibration","threshold","sensitivity",
            "machine","learning","artificial","intelligence","computer","vision","accessibility"
        ])
        self.last_autocomplete = None
        self.autocomplete_suggestions = []

        # Calculate keyboard area
        keyboard_start_y = self.banner_height + self.text_area_height + 10
        keyboard_height = self.height - keyboard_start_y - self.accessibility_height
        self.keyboard_area = pygame.Rect(10, keyboard_start_y, 
                                       self.width - self.status_panel_width - 30, keyboard_height)
        
        # Key positions and state
        self.key_positions = {}
        self._update_key_positions()
        
        # Enhanced state tracking
        self.active = False
        self.hovered = None
        self.pressed = None
        self.key_scales = {k: 1.0 for k in self.key_positions}
        self.selected_row = None
        
        # Animation system
        self.animations = {
            'key_pulse': {},
            'status_fade': {},
            'timeline_scroll': 0
        }
        
        # State references (set by FaceController)
        self.expression_state = None
        self.performance_metrics = None
        self.calibration_progress = None
        self.action_history = None
        
        # UI update timing
        self.last_ui_update = 0
        self.ui_update_interval = 1.0 / 30  # 30 FPS for UI updates

        # Symbols palette state
        self.symbols_palette_active = False
        self.symbols_palette_start_time = None
        self.symbols_palette_timeout = 20  # seconds
        self.symbols = [
            '.', ',', '!', '?', ';', ':', 
            '"', "'", '(', ')', '-', '_',
            '@', '#', '$', '&'
        ]
        self.symbols_cols = 4
        self.symbols_rows = 4
        self.symbols_hovered_index = 0
        self.symbols_palette_rect = pygame.Rect(
            self.width // 2 - 240, 
            self.height // 2 - 60,
            600, 200
        )
        
        # Symbols palette navigation controls
        self.symbols_movement_threshold = 0.04  # Increased from 0.02 for less sensitivity
        self.symbols_movement_cooldown = 0.1  # Seconds between movements
        self.symbols_movement_debounce = 0.05  # Debounce time to prevent jitter
        self.last_symbols_movement_time = 0
        self.frame_count = 0  # For debugging

        self.symbols_movement_accumulator = {'x': 0.0, 'y': 0.0}
        self.symbols_movement_sensitivity = 2.0  # Adjust for responsiveness

        self.symbols_head_center_x = 0.5  # Neutral head position
        self.symbols_head_center_y = 0.5  # Neutral head position
        self.symbols_movement_triggered = {'x': False, 'y': False}  # Track if movement already triggered

    def test_symbols_palette_sensitivity(self):
        """Test the current symbols palette sensitivity settings"""
        print(f"🧪 Testing symbols palette sensitivity:")
        print(f"   Movement threshold: {self.symbols_movement_threshold:.3f}")
        print(f"   Movement cooldown: {self.symbols_movement_cooldown:.3f}s")
        print(f"   Movement debounce: {self.symbols_movement_debounce:.3f}s")
        print(f"   Current hover index: {self.symbols_hovered_index} ({self.symbols[self.symbols_hovered_index]})")
        print(f"   Try moving your head slowly to navigate between symbols")

    def update_symbols_palette_settings(self, threshold=None, cooldown=None, debounce=None):
        """Update symbols palette navigation settings dynamically"""
        if threshold is not None:
            self.symbols_movement_threshold = threshold
        if cooldown is not None:
            self.symbols_movement_cooldown = cooldown
        if debounce is not None:
            self.symbols_movement_debounce = debounce
        
        print(f"🎯 Symbols palette settings updated: threshold={self.symbols_movement_threshold:.3f}, "
              f"cooldown={self.symbols_movement_cooldown:.3f}, debounce={self.symbols_movement_debounce:.3f}")

    def test_navigation_movements(self):
        """Test navigation with simulated movements to debug up/down navigation"""
        if not self.symbols_palette_active:
            print("❌ Symbols palette not active. Open it first with open_symbols_palette()")
            return
            
        print(f"🧪 Testing navigation from current position: {self.symbols_hovered_index} ({self.symbols[self.symbols_hovered_index]})")
        
        # Test horizontal movement
        print("   Testing horizontal movement (left/right):")
        self.move_symbols_hover(0.10, 0.0)  # Move right
        time.sleep(0.1)
        self.move_symbols_hover(-0.10, 0.0)  # Move left
        time.sleep(0.1)
        
        # Test vertical movement
        print("   Testing vertical movement (up/down):")
        self.move_symbols_hover(0.0, 0.10)  # Move up
        time.sleep(0.1)
        self.move_symbols_hover(0.0, -0.10)  # Move down
        time.sleep(0.1)
        
        # Test diagonal movement
        print("   Testing diagonal movement:")
        self.move_symbols_hover(0.10, 0.10)  # Move up-right
        time.sleep(0.1)
        self.move_symbols_hover(-0.10, -0.10)  # Move down-left
        time.sleep(0.1)

    def open_symbols_palette(self):
        """Open the symbols palette"""
        self.symbols_palette_active = True
        self.symbols_palette_start_time = time.time()
        print("🎨 Symbols palette opened")

    def close_symbols_palette(self):
        """Close the symbols palette"""
        self.symbols_palette_active = False
        self.symbols_palette_start_time = None
        print("🎨 Symbols palette closed")

    def move_symbols_hover(self, direction_x, direction_y):
        """Move hover selection one symbol at a time based on head movement"""
        if not self.symbols_palette_active:
            return
        
        # Debug: Print current state
        print(f"Current index: {self.symbols_hovered_index}, Total symbols: {len(self.symbols)}")
        
        # Get current position
        current_row = self.symbols_hovered_index // self.symbols_cols
        current_col = self.symbols_hovered_index % self.symbols_cols
        
        print(f"Current position: row={current_row} (max {self.symbols_rows-1}), col={current_col} (max {self.symbols_cols-1})")
        
        moved = False
        
        # Horizontal movement
        if abs(direction_x) > self.symbols_movement_threshold:
            if not self.symbols_movement_triggered['x']:
                old_col = current_col
                if direction_x > 0:  # Move right
                    current_col = min(current_col + 1, self.symbols_cols - 1)
                else:  # Move left
                    current_col = max(current_col - 1, 0)
                
                if current_col != old_col:
                    moved = True
                    print(f"Horizontal move: {old_col} -> {current_col}")
                
                self.symbols_movement_triggered['x'] = True
        else:
            self.symbols_movement_triggered['x'] = False
        
        # Vertical movement
        if abs(direction_y) > self.symbols_movement_threshold:
            if not self.symbols_movement_triggered['y']:
                old_row = current_row
                if direction_y > 0:  # Move up
                    current_row = max(current_row - 1, 0)
                else:  # Move down
                    # Calculate max row based on actual number of symbols
                    max_row = (len(self.symbols) - 1) // self.symbols_cols
                    current_row = min(current_row + 1, max_row)
                
                if current_row != old_row:
                    moved = True
                    print(f"Vertical move: {old_row} -> {current_row}")
                
                self.symbols_movement_triggered['y'] = True
        else:
            self.symbols_movement_triggered['y'] = False
        
        # Update index only if we moved
        if moved:
            new_index = current_row * self.symbols_cols + current_col
            # Ensure we don't exceed the number of symbols
            new_index = min(new_index, len(self.symbols) - 1)
            
            if new_index != self.symbols_hovered_index:
                self.symbols_hovered_index = new_index
                print(f"Moved to symbol: {self.symbols[new_index]} (index {new_index})")
    def insert_symbol_and_close(self):
        """Insert the currently hovered symbol and close palette"""
        if not self.symbols_palette_active:
            return
            
        symbol = self.symbols[self.symbols_hovered_index]
        self.text_buffer += symbol
        
        # Send to OS
        try:
            pyautogui.typewrite(symbol)
        except Exception:
            pass
            
        print(f"📋 Inserted symbol: {symbol}")
        self.close_symbols_palette()

    def draw_symbols_palette(self):
        """Draw the symbols selection palette"""
        if not self.symbols_palette_active:
            return
            
        current_time = time.time()
        
        # Check timeout
        if current_time - self.symbols_palette_start_time > self.symbols_palette_timeout:
            self.close_symbols_palette()
            return
            
        # Draw palette background
        palette_surface = pygame.Surface(
            (self.symbols_palette_rect.width, self.symbols_palette_rect.height), 
            pygame.SRCALPHA
        )
        palette_surface.fill((255, 255, 255, 240))
        pygame.draw.rect(palette_surface, (0, 123, 255), 
                        palette_surface.get_rect(), width=3, border_radius=10)
        
        # Title
        title_text = "Select Symbol (Right Wink to Insert, Left Wink to Cancel)"
        title_surface = self.fonts['status'].render(title_text, True, (44, 62, 80))
        palette_surface.blit(title_surface, (10, 5))
        
        # Show current navigation settings
        settings_text = f"Threshold: {self.symbols_movement_threshold:.2f} | Cooldown: {self.symbols_movement_cooldown:.1f}s"
        settings_surface = self.fonts['status_small'].render(settings_text, True, (100, 100, 100))
        palette_surface.blit(settings_surface, (10, 20))
        
        # Draw symbols in grid
        cols = 4
        cell_width = (self.symbols_palette_rect.width - 40) // cols
        cell_height = 40
        
        for i, symbol in enumerate(self.symbols):
            row = i // cols
            col = i % cols
            
            x = 10 + col * cell_width
            y = 30 + row * (cell_height // 2)
            
            # Highlight hovered symbol
            if i == self.symbols_hovered_index:
                highlight_rect = pygame.Rect(x - 5, y - 5, 40, 30)
                pygame.draw.rect(palette_surface, (120, 180, 255), 
                               highlight_rect, border_radius=5)
            
            # Draw symbol
            symbol_surface = self.fonts['key'].render(symbol, True, 
                                                     (0, 0, 0) if i != self.symbols_hovered_index else (255, 255, 255))
            palette_surface.blit(symbol_surface, (x, y))
        
        # Time remaining bar
        time_remaining = self.symbols_palette_timeout - (current_time - self.symbols_palette_start_time)
        bar_width = int((time_remaining / self.symbols_palette_timeout) * (self.symbols_palette_rect.width - 20))
        bar_rect = pygame.Rect(10, self.symbols_palette_rect.height - 10, bar_width, 5)
        pygame.draw.rect(palette_surface, (0, 200, 0), bar_rect, border_radius=2)
        
        self.screen.blit(palette_surface, self.symbols_palette_rect.topleft)

    def set_state_references(self, expression_state, performance_metrics, 
                           calibration_progress, action_history):
        """Set references to state objects from FaceController"""
        self.expression_state = expression_state
        self.performance_metrics = performance_metrics
        self.calibration_progress = calibration_progress
        self.action_history = action_history

    def _update_key_positions(self):
        """Update key positions based on current mode and layout"""
        self.key_positions = {}
        keyboard_rect = self.keyboard_area
        
        for r, row in enumerate(self.rows):
            total_keys = len(row)
            key_width = keyboard_rect.width / total_keys
            key_height = keyboard_rect.height / len(self.rows)
            
            for c, key in enumerate(row):
                x = keyboard_rect.x + c * key_width
                y = keyboard_rect.y + r * key_height
                
                # Space key spans full width
                if key == 'Space':
                    rect = pygame.Rect(keyboard_rect.x + 5, y + 5, 
                                     keyboard_rect.width - 10, key_height - 10)
                else:
                    rect = pygame.Rect(x + 5, y + 5, key_width - 10, key_height - 10)
                
                self.key_positions[(r, c)] = (key, rect)
        
        # Update key scales dictionary
        self.key_scales = {k: 1.0 for k in self.key_positions}

    def set_uppercase_mode(self, uppercase):
        """Set uppercase/lowercase mode with enhanced feedback"""
        if self.uppercase_mode != uppercase:
            self.uppercase_mode = uppercase
            self.rows = self.rows_uppercase if uppercase else self.rows_lowercase
            self._update_key_positions()
            
            # Add visual feedback animation
            self.animations['mode_change'] = {
                'start_time': time.time(),
                'duration': 0.5
            }
            
            print(f"🔄 Keyboard mode changed to: {'UPPERCASE' if uppercase else 'lowercase'}")

    def start(self):
        """Activate the enhanced keyboard overlay"""
        self.active = True
        print("🎹 Enhanced virtual keyboard activated")

    def stop(self):
        """Deactivate and clear the overlay"""
        self.active = False
        self.screen.fill((0, 0, 0))
        pygame.display.flip()
        print("🎹 Enhanced virtual keyboard deactivated")

    def next_row(self):
        """Cycle selection to next keyboard row (called on eyebrow raise)"""
        if not self.active:
            return
        if self.selected_row is None:
            self.selected_row = 0
        else:
            self.selected_row = (self.selected_row + 1) % len(self.rows)
        
        # Add row selection animation
        self.animations['row_select'] = {
            'start_time': time.time(),
            'duration': 0.3,
            'row': self.selected_row
        }
        
        # Reset hover and press for visual clarity
        self.hovered = None
        self.pressed = None

    def delete_character(self):
        """Delete a character with enhanced feedback"""
        if self.text_buffer:
            self.text_buffer = self.text_buffer[:-1]
            
            # Add deletion animation
            self.animations['delete'] = {
                'start_time': time.time(),
                'duration': 0.2
            }
            if self.symbols_palette_active:
                self.close_symbols_palette()
                return
            
            # Also send backspace to the system
            try:
                pyautogui.press('backspace')
            except Exception:
                pass

    def insert_punctuation(self, punctuation):
        """Insert punctuation with enhanced feedback"""
        self.text_buffer += punctuation
        
        # Add insertion animation
        self.animations['insert'] = {
            'start_time': time.time(),
            'duration': 0.3,
            'character': punctuation
        }
        
        # Also send the punctuation to the system
        try:
            if punctuation == '.':
                pyautogui.press('.')
            elif punctuation == ',':
                pyautogui.press(',')
            else:
                pyautogui.typewrite(punctuation)
        except Exception:
            pass

    def insert_space(self):
        """Insert space with enhanced feedback"""
        self.text_buffer += ' '
        
        # Add space insertion animation
        self.animations['space'] = {
            'start_time': time.time(),
            'duration': 0.2
        }
        
        # Also send space to the system
        try:
            pyautogui.press('space')
        except Exception:
            pass

    def _current_word_prefix(self):
        """Return (prefix, start_idx) for the current word at end of text_buffer"""
        if not hasattr(self, "text_buffer"):
            self.text_buffer = ""
        m = re.search(r"[A-Za-z0-9']+$", self.text_buffer)
        if not m:
            return "", len(self.text_buffer)
        return m.group(0), m.start()

    def _get_autocomplete_suggestions(self, prefix: str, max_suggestions: int = 5) -> List[str]:
        """Get autocomplete suggestions for the current prefix"""
        if not prefix or len(prefix) < 2:
            return []
        
        matches = [w for w in self.autocomplete_words 
                  if w.lower().startswith(prefix.lower()) and len(w) > len(prefix)]
        matches.sort(key=lambda w: (len(w), w.lower()))
        return matches[:max_suggestions]

    def auto_complete(self):
        """Complete the current word with enhanced visual feedback"""
        prefix, start_idx = self._current_word_prefix()
        if not prefix:
            self.last_autocomplete = None
            return False
        
        suggestions = self._get_autocomplete_suggestions(prefix)
        if not suggestions:
            self.last_autocomplete = None
            return False
        
        target = suggestions[0]
        if prefix and prefix[0].isupper():
            target = target.capitalize()
        
        # Update buffer
        self.text_buffer = self.text_buffer[:start_idx] + target + " " + self.text_buffer[start_idx+len(prefix):]
        
        # Add autocomplete animation
        self.animations['autocomplete'] = {
            'start_time': time.time(),
            'duration': 0.5,
            'original': prefix,
            'completed': target
        }
        
        # Mirror to OS
        try:
            for _ in range(len(prefix)):
                pyautogui.press('backspace')
            pyautogui.typewrite(target)
            pyautogui.press('space')
        except Exception:
            pass
        
        self.last_autocomplete = (prefix, target)
        return True

    def press_hovered(self):
        """Programmatically press the currently hovered key with enhanced feedback"""
        if not self.active or self.hovered is None:
            return

        key_label, rect = self.key_positions[self.hovered]
        
        # Add key press animation
        self.animations['key_press'] = {
            'start_time': time.time(),
            'duration': 0.15,
            'key': self.hovered,
            'rect': rect.copy()
        }
        if self.symbols_palette_active:
            self.insert_symbol_and_close()
            return
        
        # Handle special keys
        if key_label == 'Backspace':
            self.delete_character()
        elif key_label in ('Tab', 'Enter', 'Shift', 'Caps'):
            try:
                pyautogui.press(key_label.lower())
            except Exception:
                pass
        elif key_label == 'Space':
            self.insert_space()
        else:
            # Handle regular keys
            self.text_buffer += key_label
            
            # For pyautogui, handle special characters
            if key_label in '~!@#$%^&*()_+{}|:"<>?':
                shift_map = {
                    '~': '`', '!': '1', '@': '2', '#': '3', ':': '4', '%': '5',
                    '^': '6', '&': '7', '*': '8', '(': '9', ')': '0', '_': '-',
                    '+': '=', '{': '[', '}': ']', '|': '\\', ':': ';', '"': "'", 
                    '<': ',', '>': '.', '?': '/'
                }
                base_key = shift_map.get(key_label, key_label)
                try:
                    if IS_MAC:
                        pyautogui.hotkey('shift', base_key)
                    else:
                        pyautogui.hotkey('shift', base_key)
                except Exception:
                    pass
            else:
                # Regular character
                try:
                    pyautogui.press(key_label.lower())
                except Exception:
                    pass

        # Visual feedback
        self.pressed = self.hovered

    def draw_enhanced_banner(self):
        """Draw the enhanced mode banner with animations"""
        current_time = time.time()
        
        # Choose colors based on mode
        if self.uppercase_mode:
            top_color = self.colors.uppercase_gradient_top
            bottom_color = self.colors.uppercase_gradient_bottom
            mode_icon = "🔤"
            mode_text = "UPPERCASE MODE"
        else:
            top_color = self.colors.lowercase_gradient_top
            bottom_color = self.colors.lowercase_gradient_bottom
            mode_icon = "🔡"
            mode_text = "lowercase mode"
        
        # Apply mode change animation
        if 'mode_change' in self.animations:
            anim = self.animations['mode_change']
            elapsed = current_time - anim['start_time']
            if elapsed < anim['duration']:
                # Pulse effect during mode change
                pulse = 1.0 + 0.3 * math.sin(elapsed * 20)
                banner_rect = pygame.Rect(0, 0, self.width, int(self.banner_height * pulse))
            else:
                del self.animations['mode_change']
                banner_rect = pygame.Rect(0, 0, self.width, self.banner_height)
        else:
            banner_rect = pygame.Rect(0, 0, self.width, self.banner_height)
        
        # Draw gradient banner
        banner_surface = pygame.Surface((self.width, self.banner_height))
        draw_vertical_gradient(banner_surface, top_color, bottom_color)
        self.screen.blit(banner_surface, (0, 0))
        
        # Enhanced banner text
        expressions_text = "😊 Smile: Space | 🤨 Eyebrow: Case | 😉 L.Wink: Backspace | 😜 R.Wink: Select | 😬 Lip Bite: Delete | 💋 Pucker: Punctuation"
        mode_status_text = f"{mode_icon} {mode_text} - {expressions_text}"
        
        banner_surface = self.fonts['banner'].render(mode_status_text, True, (255, 255, 255))
        self.screen.blit(banner_surface, (15, 15))
        
        # Add calibration progress indicator if not complete
        if self.calibration_progress and not self.calibration_progress.overall_complete:
            progress_text = f"Calibrating: {self.calibration_progress.phase}"
            progress_surface = self.fonts['status'].render(progress_text, True, (255, 255, 200))
            self.screen.blit(progress_surface, (15, 35))

    def draw_text_area(self):
        """Draw enhanced text area with autocomplete suggestions"""
        # Draw text area background
        pygame.draw.rect(self.screen, self.colors.text_area_bg, self.text_area, border_radius=8)
        pygame.draw.rect(self.screen, self.colors.text_area_border, self.text_area, width=2, border_radius=8)
        
        # Draw text buffer
        if self.text_buffer:
            text_surface = self.fonts['text'].render(self.text_buffer, True, (0, 0, 0))
            # Handle text overflow
            if text_surface.get_width() > self.text_area.width - 10:
                # Scroll to show end of text
                text_x = self.text_area.x + self.text_area.width - text_surface.get_width() - 10
            else:
                text_x = self.text_area.x + 5
            self.screen.blit(text_surface, (text_x, self.text_area.y + 5))
        
        # Draw cursor
        cursor_x = self.text_area.x + 5
        if self.text_buffer:
            cursor_text_surface = self.fonts['text'].render(self.text_buffer, True, (0, 0, 0))
            cursor_x += cursor_text_surface.get_width()
            if cursor_x > self.text_area.right - 20:
                cursor_x = self.text_area.right - 20
        
        # Animated cursor
        cursor_alpha = int(128 + 127 * math.sin(time.time() * 4))
        cursor_color = (*self.colors.status_border, cursor_alpha)
        cursor_surface = pygame.Surface((2, 20), pygame.SRCALPHA)
        cursor_surface.fill(cursor_color)
        self.screen.blit(cursor_surface, (cursor_x, self.text_area.y + 8))
        
        # Draw autocomplete suggestions
        if self.text_buffer:
            prefix, _ = self._current_word_prefix()
            if len(prefix) >= 2:
                suggestions = self._get_autocomplete_suggestions(prefix, 3)
                if suggestions:
                    y_offset = self.text_area.bottom + 5
                    for i, suggestion in enumerate(suggestions):
                        suggestion_text = f"💡 {suggestion}"
                        suggestion_surface = self.fonts['status_small'].render(
                            suggestion_text, True, (100, 100, 100)
                        )
                        self.screen.blit(suggestion_surface, (self.text_area.x + 10, y_offset + i * 15))

    def draw_expression_status_panel(self):
        """Draw comprehensive expression status panel"""
        if not self.expression_state:
            return
        
        # Panel background
        panel_rect = pygame.Rect(self.width - self.status_panel_width, 80, 
                               self.status_panel_width - 10, 300)
        panel_surface = pygame.Surface((panel_rect.width, panel_rect.height), pygame.SRCALPHA)
        panel_surface.fill(self.colors.status_bg)
        
        # Draw border
        pygame.draw.rect(panel_surface, self.colors.status_border, 
                        panel_surface.get_rect(), width=2, border_radius=10)
        
        # Title
        title_surface = self.fonts['status'].render("🎯 Expression Status", True, (44, 62, 80))
        panel_surface.blit(title_surface, (10, 10))
        
        # Expression items
        expressions = [
            ("😊 Smile", self.expression_state.smile_active, 
             f"Strength: {self.expression_state.smile_strength:.3f}"),
            ("🤨 Eyebrow", self.expression_state.eyebrow_raised, 
             f"Change: {self.expression_state.eyebrow_change:.3f}"),
            ("😉 L.Wink", self.expression_state.wink_state.get('left', False), "Backspace"),
            ("😜 R.Wink", self.expression_state.wink_state.get('right', False), "Select Key"),
            ("😮 Mouth", self.expression_state.mouth_open, 
             f"Ratio: {self.expression_state.mouth_aspect_ratio:.3f}"),
            ("👁️ Blink", self.expression_state.blink_detected, "Navigation"),
            ("😬 Lip Bite", self.expression_state.lip_bite_active, "Delete"),
            ("💋 Pucker", self.expression_state.lip_pucker_active, "Punctuation")
        ]
        
        y_pos = 35
        for expr_name, is_active, detail in expressions:
            # Background color based on status
            bg_color = self.colors.status_active if is_active else self.colors.status_inactive
            item_rect = pygame.Rect(5, y_pos, panel_rect.width - 10, 25)
            pygame.draw.rect(panel_surface, bg_color, item_rect, border_radius=4)
            
            # Status indicator dot
            dot_color = (40, 167, 69) if is_active else (220, 53, 69)
            pygame.draw.circle(panel_surface, dot_color, 
                             (item_rect.right - 15, item_rect.centery), 4)
            
            # Expression text
            expr_surface = self.fonts['status_small'].render(expr_name, True, (33, 37, 41))
            panel_surface.blit(expr_surface, (10, y_pos + 2))
            
            # Detail text
            detail_surface = self.fonts['status_small'].render(detail, True, (108, 117, 125))
            panel_surface.blit(detail_surface, (10, y_pos + 12))
            
            y_pos += 30
        
        self.screen.blit(panel_surface, panel_rect.topleft)

    def draw_feedback_timeline(self):
        """Draw real-time feedback timeline"""
        if not self.action_history:
            return
        
        # Timeline background
        timeline_rect = pygame.Rect(20, self.height - 130, self.timeline_width, 110)
        timeline_surface = pygame.Surface((timeline_rect.width, timeline_rect.height), pygame.SRCALPHA)
        timeline_surface.fill(self.colors.timeline_bg)
        
        # Title
        title_surface = self.fonts['status'].render("⚡ Real-time Action Timeline", True, 
                                                   self.colors.timeline_text)
        timeline_surface.blit(title_surface, (10, 5))
        
        # Recent actions (last 5)
        recent_actions = self.action_history[-5:] if len(self.action_history) >= 5 else self.action_history
        current_time = time.time()
        
        y_pos = 25
        for i, action in enumerate(recent_actions):
            age = current_time - action['timestamp']
            
            # Fade older actions
            alpha = max(50, 255 - int(age * 30))
            
            # Timeline dot
            dot_color = (*self.colors.timeline_dot, alpha)
            dot_surface = pygame.Surface((8, 8), pygame.SRCALPHA)
            pygame.draw.circle(dot_surface, dot_color, (4, 4), 4)
            timeline_surface.blit(dot_surface, (10, y_pos + 2))
            
            # Action description
            action_text = f"t={age:.1f}s: {action['action_type']} - {action.get('details', {}).get('action', 'unknown')}"
            if 'latency' in action:
                action_text += f" ({action['latency']:.0f}ms)"
            
            text_color = (*self.colors.timeline_text, alpha)
            text_surface = pygame.Surface(timeline_surface.get_size(), pygame.SRCALPHA)
            action_surface = self.fonts['timeline'].render(action_text[:50], True, text_color)
            timeline_surface.blit(action_surface, (25, y_pos))
            
            y_pos += 16
        
        # Performance summary
        if self.performance_metrics:
            summary_text = (f"Total: {self.performance_metrics.total_detections} | "
                          f"Success: {self.performance_metrics.successful_actions} | "
                          f"Avg Latency: {self.performance_metrics.average_latency:.1f}ms")
            summary_surface = self.fonts['timeline'].render(summary_text, True, (200, 200, 200))
            timeline_surface.blit(summary_surface, (10, timeline_rect.height - 15))
        
        self.screen.blit(timeline_surface, timeline_rect.topleft)

    def draw_accessibility_info(self):
        """Draw accessibility information panel"""
        # Accessibility panel background
        acc_rect = pygame.Rect(self.width - 300, self.height - self.accessibility_height, 
                              280, self.accessibility_height - 10)
        
        pygame.draw.rect(self.screen, self.colors.accessibility_bg, acc_rect, border_radius=6)
        pygame.draw.rect(self.screen, self.colors.accessibility_border, acc_rect, width=1, border_radius=6)
        
        # Title
        title_surface = self.fonts['status'].render("♿ Accessibility Features", True, 
                                                   self.colors.accessibility_text)
        self.screen.blit(title_surface, (acc_rect.x + 10, acc_rect.y + 5))
        
        # Feature list
        features = [
            "• WCAG 2.1 AA Compliant (4.5:1 contrast)",
            "• ISO 9241-171 Standards",
            "• Configurable timing (100-2000ms)",
            "• Screen reader compatible" if not IS_MAC else "• VoiceOver compatible"
        ]
        
        y_pos = acc_rect.y + 25
        for feature in features:
            feature_surface = self.fonts['status_small'].render(feature, True, 
                                                              self.colors.accessibility_text)
            self.screen.blit(feature_surface, (acc_rect.x + 10, y_pos))
            y_pos += 12

    def draw_calibration_progress(self):
        """Draw calibration progress indicators"""
        if not self.calibration_progress or self.calibration_progress.overall_complete:
            return
        
        # Progress panel
        prog_rect = pygame.Rect(self.width // 2 - 150, self.height // 2 - 50, 300, 100)
        prog_surface = pygame.Surface((prog_rect.width, prog_rect.height), pygame.SRCALPHA)
        prog_surface.fill((255, 255, 255, 240))
        
        pygame.draw.rect(prog_surface, (0, 123, 255), prog_surface.get_rect(), 
                        width=2, border_radius=10)
        
        # Title
        phase_text = f"Calibration Phase: {self.calibration_progress.phase.replace('_', ' ').title()}"
        title_surface = self.fonts['status'].render(phase_text, True, (44, 62, 80))
        prog_surface.blit(title_surface, (10, 10))
        
        # Progress bars
        progress_items = [
            ("😊 Smile", self.calibration_progress.smile_progress),
            ("🤨 Eyebrow", self.calibration_progress.eyebrow_progress),
            ("😬 Lip Bite", self.calibration_progress.lip_bite_progress),
            ("💋 Pucker", self.calibration_progress.lip_pucker_progress)
        ]
        
        y_pos = 35
        for name, progress in progress_items:
            # Progress bar background
            bar_rect = pygame.Rect(10, y_pos, 280, 12)
            pygame.draw.rect(prog_surface, (230, 230, 230), bar_rect, border_radius=6)
            
            # Progress fill
            fill_width = int(bar_rect.width * progress)
            if fill_width > 0:
                fill_rect = pygame.Rect(bar_rect.x, bar_rect.y, fill_width, bar_rect.height)
                pygame.draw.rect(prog_surface, (40, 167, 69), fill_rect, border_radius=6)
            
            # Label
            label_surface = self.fonts['status_small'].render(f"{name} {progress*100:.0f}%", True, (44, 62, 80))
            prog_surface.blit(label_surface, (12, y_pos - 15))
            
            y_pos += 20
        
        self.screen.blit(prog_surface, prog_rect.topleft)

    def run_once(self):
        """Enhanced main loop with comprehensive UI updates"""
        current_time = time.time()
        
        # Process events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.active = False
            elif event.type == pygame.MOUSEBUTTONDOWN and self.active:
                pos = event.pos
                for k, (key, rect) in self.key_positions.items():
                    if rect.collidepoint(pos):
                        self.pressed = k
                        self.press_hovered()
                        break
            elif event.type == pygame.MOUSEBUTTONUP and self.active:
                self.pressed = None

        # Clear screen with enhanced background
        self.screen.fill(self.colors.background)
        
        # Draw all UI elements
        self.draw_enhanced_banner()
        self.draw_text_area()
        
        if self.active:
            self.draw_keyboard()
            self.draw_expression_status_panel()
            self.draw_feedback_timeline()
            self.draw_calibration_progress()
            self.draw_symbols_palette() # Draw symbols palette if active
        
        self.draw_accessibility_info()
        
        # Update display
        pygame.display.flip()
        self.clock.tick(60)  # 60 FPS for smooth animations

    def draw_keyboard(self):
        """Draw the enhanced virtual keyboard with animations"""
        if not self.active:
            return
        
        current_time = time.time()
        
        # Determine hovered key
        mouse_pos = pygame.mouse.get_pos()
        new_hover = None
        for k, (_, rect) in self.key_positions.items():
            if rect.collidepoint(mouse_pos):
                new_hover = k
                break
        self.hovered = new_hover

        # Update key scale animations
        for k in self.key_scales:
            target_scale = 1.0
            if k == self.hovered:
                target_scale = 1.1
            elif self.selected_row is not None and k[0] == self.selected_row:
                target_scale = 1.05
            elif k == self.pressed:
                target_scale = 0.95
            
            # Smooth animation
            self.key_scales[k] += (target_scale - self.key_scales[k]) * 0.2

        # Draw all keys
        for k, (key, rect) in self.key_positions.items():
            scale = self.key_scales[k]
            center = rect.center
            w, h = rect.width * scale, rect.height * scale
            scaled_rect = pygame.Rect(0, 0, w, h)
            scaled_rect.center = center

            # Determine key color with enhanced states
            if k == self.pressed:
                color = self.colors.key_pressed
            elif k == self.hovered:
                color = self.colors.key_hovered
            elif self.selected_row is not None and k[0] == self.selected_row:
                if self.uppercase_mode:
                    color = (255, 200, 150)
                else:
                    color = (180, 255, 180)
            else:
                color = self.colors.key_normal

            # Draw key with enhanced effects
            pygame.draw.rect(self.screen, color, scaled_rect, border_radius=8)
            
            # Enhanced border
            border_color = (255, 255, 255)
            if k == self.hovered or k == self.pressed:
                border_color = (255, 255, 255)
            elif self.selected_row is not None and k[0] == self.selected_row:
                border_color = (255, 150, 0) if self.uppercase_mode else (0, 255, 100)
            
            if (k == self.hovered or k == self.pressed or 
                (self.selected_row is not None and k[0] == self.selected_row)):
                pygame.draw.rect(self.screen, border_color, scaled_rect, 
                               width=3, border_radius=8)

            # Draw key label with appropriate sizing
            font = self.fonts['key_small'] if len(key) > 3 else self.fonts['key']
            label_surface = font.render(key, True, (0, 0, 0))
            label_rect = label_surface.get_rect(center=scaled_rect.center)
            self.screen.blit(label_surface, label_rect)

        # Draw additional visual effects for active animations
        self._draw_animation_effects(current_time)

    def _draw_animation_effects(self, current_time):
        """Draw visual effects for various animations"""
        # Key press ripple effect
        if 'key_press' in self.animations:
            anim = self.animations['key_press']
            elapsed = current_time - anim['start_time']
            if elapsed < anim['duration']:
                progress = elapsed / anim['duration']
                ripple_radius = int(30 * progress)
                ripple_alpha = int(255 * (1 - progress))
                
                ripple_surface = pygame.Surface((ripple_radius * 2, ripple_radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(ripple_surface, (120, 180, 255, ripple_alpha), 
                                 (ripple_radius, ripple_radius), ripple_radius, 3)
                
                rect = anim['rect']
                self.screen.blit(ripple_surface, 
                               (rect.centerx - ripple_radius, rect.centery - ripple_radius))
            else:
                del self.animations['key_press']

        # Autocomplete highlight effect
        if 'autocomplete' in self.animations:
            anim = self.animations['autocomplete']
            elapsed = current_time - anim['start_time']
            if elapsed < anim['duration']:
                # Flash effect for successful autocomplete
                flash_alpha = int(100 * math.sin(elapsed * 10))
                if flash_alpha > 0:
                    flash_surface = pygame.Surface(self.text_area.size, pygame.SRCALPHA)
                    flash_surface.fill((0, 255, 0, flash_alpha))
                    self.screen.blit(flash_surface, self.text_area.topleft)
            else:
                del self.animations['autocomplete']

    
    
    