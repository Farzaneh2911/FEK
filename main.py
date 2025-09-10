#!/usr/bin/env python3
"""
Enhanced Face Controller with Comprehensive Expression Detection

Features:
- Head movement → Cursor control
- Head nods → Scrolling  
- Eye blinks → Key press/click
- Mouth opening → Toggle keyboard on/off
- Eyebrow raises → Navigate keyboard rows
- 😊 SMILE → Insert space + autocomplete
- 🤨 EYEBROW → Toggle UPPERCASE/lowercase mode
- 😉 LEFT WINK → Backspace
- 😜 RIGHT WINK → Select hovered key
- 😬 LIP BITE → Delete characters
- 💋 LIP PUCKER → Insert punctuation (. or ,)
"""

import time
import signal
import sys
import os
import logging

# Check if we're on Mac for platform-specific features
IS_MAC = sys.platform == 'darwin'

try:
    from facecontroller import FaceController
    print("✅ FaceController imported successfully")
except ImportError as e:
    print(f"❌ Failed to import FaceController: {e}")
    print("💡 Make sure all dependencies are installed:")
    print("   pip install -r requirements.txt")
    sys.exit(1)

def print_instructions():
    """Print colorful usage instructions with platform detection"""
    platform_icon = "🍎" if IS_MAC else "💻"
    
    print("=" * 70)
    print(f"{platform_icon} ENHANCED FACIAL EXPRESSION KEYBOARD CONTROL")
    print("=" * 70)
    print("")
    print("📋 CONTROLS:")
    print("   👀 Head Movement    → Move cursor")
    print("   🔄 Head Nods        → Scroll up/down")
    print("   👁️  Eye Blinks       → Press key/click")
    print("   👄 Mouth Opening    → Toggle keyboard on/off")
    print("   🤨 Eyebrow Raises   → Navigate keyboard rows")
    print("   😊 SMILE            → Insert space + autocomplete")
    print("   🤨 EYEBROW          → Toggle UPPERCASE/lowercase")
    print("   😉 LEFT WINK        → Backspace")
    print("   😜 RIGHT WINK       → Select key")
    print("   😬 LIP BITE         → Delete characters")
    print("   💋 LIP PUCKER       → Insert punctuation")
    print("")
    print("🚀 ENHANCED GETTING STARTED:")
    print("   1. Keep neutral expression for 5-10 seconds (calibration)")
    print("   2. Open mouth briefly to show virtual keyboard")
    print("   3. Raise eyebrows to select keyboard rows")
    print("   4. Move head to hover over desired keys")
    print("   5. Blink or wink to press keys")
    print("   6. Use expressions for special functions!")
    print("")
    print("💡 EXPRESSION TIPS:")
    print("   • 😊 SMILE: Hold for 1 second, lift mouth corners")
    print("   • 🤨 EYEBROW: Raise eyebrows up/down for case switching")
    print("   • 😬 LIP BITE: Hold for 0.5 seconds, compress lips")
    print("   • 💋 PUCKER: Push lips forward - duration matters!")
    print("      - Quick pucker (~0.3s) = period (.)")
    print("      - Long pucker (~1.2s) = comma (,)")
    print("   • Orange banner = UPPERCASE mode")
    print("   • Pink banner = lowercase mode")
    print("")
    if IS_MAC:
        print("🍎 MAC ENHANCED FEATURES:")
        print("   • Optimized camera settings for Mac")
        print("   • Retina display support")
        print("   • VoiceOver compatibility")
        print("   • Reduced latency processing")
    else:
        print("💻 PC ENHANCED FEATURES:")
        print("   • Cross-platform compatibility")
        print("   • High DPI awareness")
        print("   • Screen reader support")
    print("")
    print("⚠️  Remember: Stay still during initial calibration!")
    print("   Complete ALL expression calibrations for best results")
    print("=" * 70)

class ApplicationController:
    def __init__(self):
        self.face_controller = None
        self.virtual_keyboard = None
        
        # Enhanced session tracking
        self.session_start = time.time()
        self.platform = "macOS" if IS_MAC else sys.platform
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('face_controller.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Enhanced Application Controller started on {self.platform}")

    def signal_handler(self, signum, frame):
        print(f"\n🛑 Received shutdown signal, performing graceful shutdown...")
        
        if self.face_controller:
            print("   Stopping face controller...")
            self.face_controller.stop()
        
        # Save session info
        duration = time.time() - self.session_start
        print(f"   Session duration: {duration/60:.1f} minutes")
        
        print("✅ Enhanced shutdown completed successfully.")
        sys.exit(0)

    def check_system_requirements(self):
        """Check if system meets requirements"""
        print("\n🔍 Checking system requirements...")
        
        # Check Python version
        if sys.version_info < (3, 8):
            print("❌ Python 3.8+ required")
            return False
        print(f"✅ Python {sys.version.split()[0]}")
        
        # Check camera availability
        try:
            import cv2
            cap = cv2.VideoCapture(0)
            if cap.isOpened():
                print("✅ Camera access available")
                cap.release()
            else:
                print("⚠️  Camera access restricted - check permissions")
                if IS_MAC:
                    print("   Go to System Preferences > Security & Privacy > Camera")
        except Exception as e:
            print(f"❌ Camera check failed: {e}")
            return False
        
        # Check dependencies
        required_modules = ['pygame', 'mediapipe', 'pyautogui']
        missing = []
        for module in required_modules:
            try:
                __import__(module)
            except ImportError:
                missing.append(module)
        
        if missing:
            print(f"❌ Missing modules: {missing}")
            print("   Run: pip install -r requirements.txt")
            return False
        print("✅ All dependencies available")
        
        return True

    def run(self):
        print_instructions()
        print("\n🚀 Starting Enhanced Facial Expression Control…")
        
        # Check system requirements first
        if not self.check_system_requirements():
            print("\n❌ System requirements not met. Please resolve issues above.")
            return
        
        choice = input("\nPress Enter to start or 'q' to quit: ").strip().lower()
        if choice == 'q':
            print("👋 Goodbye!")
            return

        print("\n🔧 Initializing enhanced face controller...")
        
        # Initialize face controller with error handling
        try:
            self.face_controller = FaceController()
            print("✅ Face controller initialized successfully")
            
            # Check for enhanced features
            if hasattr(self.face_controller, 'virtual_keyboard'):
                self.virtual_keyboard = self.face_controller.virtual_keyboard
                print("🎹 Enhanced virtual keyboard available")
            else:
                print("⚠️  Basic virtual keyboard mode")
                
            if hasattr(self.face_controller, 'settings_manager'):
                print("🎛️  Settings management available")
                
            if hasattr(self.face_controller, 'performance_metrics'):
                print("📊 Performance monitoring active")
                
        except Exception as e:
            print(f"❌ Error initializing face controller: {e}")
            self.logger.error(f"Initialization failed: {e}")
            print("\n💡 Troubleshooting tips:")
            print("   1. Check camera permissions")
            print("   2. Close other apps using the camera")
            print("   3. Try running: pip install --upgrade -r requirements.txt")
            return

        # Setup signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

        print("\n📹 Starting enhanced camera and face tracking...")
        self.face_controller.start()
        
        print("\n" + "="*60)
        print("🎉 ENHANCED SYSTEM ACTIVE!")
        print("="*60)
        print("📊 Calibration Phase:")
        print("   • Keep a NEUTRAL expression for 5-10 seconds")
        print("   • Don't smile, frown, or raise eyebrows yet")
        print("   • Look straight at the camera")
        print("   • Complete ALL expression calibrations for best results")
        print("\n🎯 After calibration messages appear:")
        print("   • Try all the enhanced controls listed above")
        print("   • 😊 SMILE to test space insertion + autocomplete!")
        print("   • 🤨 EYEBROW to test case mode switching!")
        print("   • 😉 LEFT WINK to test backspace!")
        print("   • 😜 RIGHT WINK to test key selection!")
        print("   • 😬 BITE LIP to test character deletion!")
        print("   • 💋 PUCKER LIPS to test punctuation insertion!")
        print("\n📺 Monitor the enhanced virtual keyboard for:")
        print("   • Real-time expression status (if available)")
        print("   • Performance metrics and timing")
        print("   • Calibration progress indicators")
        print("🔴 Press Ctrl+C for graceful shutdown")
        print("="*60)

        try:
            frame_count = 0
            last_status_time = 0
            calibration_announced = False
            
            while True:
                current_time = time.time()
                
                # Pump enhanced virtual keyboard UI if available
                if self.virtual_keyboard:
                    try:
                        self.virtual_keyboard.run_once()
                    except Exception as e:
                        self.logger.debug(f"Virtual keyboard error: {e}")
                
                # Enhanced calibration monitoring
                if (not calibration_announced and 
                    hasattr(self.face_controller, 'calibration_progress')):
                    try:
                        progress = self.face_controller.calibration_progress
                        if hasattr(progress, 'overall_complete') and progress.overall_complete:
                            print("\n🎉 COMPREHENSIVE CALIBRATION COMPLETED!")
                            print("   ✅ All expressions calibrated and optimized")
                            print("   📊 Thresholds adapted for your facial structure")
                            print("   🎯 Enhanced system ready for full operation!")
                            calibration_announced = True
                    except Exception as e:
                        self.logger.debug(f"Calibration check error: {e}")
                
                # Enhanced periodic status updates
                frame_count += 1
                if frame_count % 450 == 0:  # Every ~15 seconds at 30 FPS
                    if current_time - last_status_time > 10:
                        self.show_enhanced_status()
                        last_status_time = current_time
                
                # Throttle loop for optimal performance
                time.sleep(0.03)  # ~30 FPS
                
        except KeyboardInterrupt:
            pass
        finally:
            print("\n" + "="*50)
            print("👋 Stopping enhanced controllers…")
            if self.face_controller:
                self.face_controller.stop()
            
            # Enhanced shutdown summary
            duration = time.time() - self.session_start
            print(f"\n📈 Enhanced Session Summary:")
            print(f"   Duration: {duration/60:.1f} minutes")
            print(f"   Platform: {self.platform}")
            
            # Show performance metrics if available
            if (self.face_controller and 
                hasattr(self.face_controller, 'get_comprehensive_status')):
                try:
                    status = self.face_controller.get_comprehensive_status()
                    metrics = status['performance_metrics']
                    print(f"   Total Detections: {metrics['total_detections']}")
                    print(f"   Successful Actions: {metrics['successful_actions']}")
                    print(f"   Average Latency: {metrics['average_latency']:.1f}ms")
                except Exception as e:
                    self.logger.debug(f"Status summary error: {e}")
            
            print("✅ Enhanced application stopped successfully.")
            print("🙏 Thank you for using Enhanced Face Controller!")
            print("📊 Session data logged for future improvements.")
            print("="*50)

    def show_enhanced_status(self):
        """Show enhanced system status if available"""
        try:
            if not self.face_controller:
                return
                
            # Try to get comprehensive status
            if hasattr(self.face_controller, 'get_comprehensive_status'):
                status = self.face_controller.get_comprehensive_status()
                
                perf = status['performance_metrics']
                accuracy = perf.get('accuracy_rate', 0)
                
                # Show active expressions
                expr = status['expression_state']
                active = []
                if expr.get('smile_active'):
                    active.append(f"😊({expr.get('smile_strength', 0):.2f})")
                if expr.get('eyebrow_raised'):
                    active.append(f"🤨({expr.get('eyebrow_change', 0):.2f})")
                if expr.get('wink_state', {}).get('left'):
                    active.append("😉")
                if expr.get('wink_state', {}).get('right'):
                    active.append("😜")
                if expr.get('lip_bite_active'):
                    active.append("😬")
                if expr.get('lip_pucker_active'):
                    active.append("💋")
                
                print(f"\n📊 Enhanced Status - Detections: {perf['total_detections']}, "
                      f"Success Rate: {accuracy:.1f}%, "
                      f"Latency: {perf['average_latency']:.1f}ms")
                
                if active:
                    print(f"🎭 Active Expressions: {', '.join(active)}")
                    
            else:
                # Fallback to basic status
                print(f"\n📊 Basic Status: System running normally")
                    
        except Exception as e:
            self.logger.debug(f"Status display error: {e}")

if __name__ == "__main__":
    try:
        app = ApplicationController()
        app.run()
    except KeyboardInterrupt:
        print("\n👋 Enhanced Face Controller interrupted by user")
    except Exception as e:
        print(f"\n💥 Fatal error: {e}")
        logging.error(f"Fatal application error: {e}")
        sys.exit(1)