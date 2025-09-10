# Facial Expression Keyboard Control System
A real-time facial expression-based typing interface that enables hands-free computer control using standard webcam hardware. This assistive technology system detects facial expressions and head movements to control a virtual keyboard, making computer access possible for users with motor impairments.

🎯 Features
Core Functionality

Head Movement → Cursor control
Facial Expressions → Keyboard actions
Real-time Detection → Sub-100ms latency
Virtual Keyboard → On-screen typing interface
Adaptive Calibration → Personalized thresholds

Supported Expressions

😊 Smile → Insert space
🤨 Eyebrow Raise → Toggle UPPERCASE/lowercase
😉 Left Wink → Backspace
😜 Right Wink → Select key
😬 Lip Bite → Delete character
👄 Mouth Opening → Toggle keyboard on/off
🔄 Head Nods → Scroll up/down

📋 Requirements
Hardware

Standard webcam (640×480 minimum resolution)
Computer with Intel i5 processor or equivalent
4GB RAM minimum

Software

Python 3.8 or higher
Windows 10/11, macOS 10.15+, or Ubuntu 20.04+

🚀 Installation

Clone the repository:

bashgit clone https://github.com/yourusername/facial-expression-keyboard.git
cd facial-expression-keyboard

Create a virtual environment:

bashpython -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

Install dependencies:

bashpip install -r requirements.txt
Dependencies

mediapipe (0.10.21) - Facial landmark detection
opencv-python (4.5.2) - Camera interface
pygame (2.1.0) - Virtual keyboard UI
pyautogui (0.9.53) - System input control
pynput - Keyboard shortcuts (optional)

💻 Usage
Quick Start
bashpython main.py
First Time Setup

Camera Permission: Grant camera access when prompted
Calibration Phase: Keep a neutral expression for 5-10 seconds
Expression Training: Follow on-screen prompts to calibrate each expression
Start Typing: Open mouth to show virtual keyboard

Controls Reference
ExpressionActionHold DurationSmileInsert space0.8sEyebrow upUPPERCASE modeImmediateEyebrow downlowercase modeImmediateLeft winkBackspace0.1sRight winkSelect key0.1sLip biteDelete character0.5sQuick puckerInsert period (.)0.3sLong puckerOpen symbols palette0.6sMouth openToggle keyboard1.0s

⚙️ Configuration
Settings File
The system uses face_control_config.json for persistent settings:
json{
  "sensitivity": 2.7,
  "blink_threshold": 0.032,
  "smile_threshold": 0.08,
  "eyebrow_threshold": 0.008,
  "mouth_open_threshold": 0.5
}
Dynamic Adjustment

macOS: Press Cmd+Space to toggle adjustment mode
Windows/Linux: Press Caps Lock to toggle adjustment mode
Use arrow keys to adjust sensitivity in real-time

🏗️ Architecture
Module Structure
facial-expression-keyboard/
├── main.py                 # Application entry point
├── facecontroller.py       # Expression detection engine
├── virtualkeyboard.py      # Virtual keyboard UI
├── settings_manager.py     # Configuration management
└── requirements.txt        # Python dependencies
Key Components

FaceController: MediaPipe integration, expression detection algorithms
VirtualKeyboard: Pygame-based UI with visual feedback
SettingsManager: Dynamic configuration and persistence
ExpressionState: Real-time state tracking

📊 Performance
System Metrics

Processing Latency: ~89ms average
Expression Accuracy: 88-95% across gestures
CPU Usage: ~12% on Intel i5
Memory Footprint: <60MB
Frame Rate: 30 FPS consistent

Typing Performance

Speed: 3-5 WPM after training
Accuracy: 94.7% character-level
Learning Curve: 44% improvement in first hour

🔧 Troubleshooting
Common Issues
Camera not detected:

Check camera permissions in system settings
Close other applications using the camera
Try python -m cv2 to test OpenCV installation

High CPU usage:

Reduce camera resolution in settings
Increase frame skip interval
Disable debug output

Poor expression detection:

Ensure good lighting (400-600 lux)
Position camera at eye level
Re-run calibration in current environment
Adjust thresholds using dynamic settings

Lag or delays:

Close unnecessary background applications
Check if antivirus is scanning Python processes
Verify MediaPipe is using CPU optimization

🤝 Accessibility
Standards Compliance

WCAG 2.1 AA contrast ratios (4.5:1)
ISO 9241-171 software accessibility
Configurable timing (100-2000ms)
Screen reader compatible

Adaptive Features

User-specific calibration
Dynamic threshold adjustment
Three-scale temporal adaptation
Environmental robustness

📚 Research Background
This system implements research from:

MediaPipe Face Mesh (Lugaresi et al., 2019)
Ability-based design principles (Wobbrock et al., 2011)
HCI latency thresholds (MacKenzie & Ware, 1993)

Based on MSc dissertation research in assistive technology and human-computer interaction.
📄 License
This project is for educational and research purposes. See LICENSE file for details.
🙏 Acknowledgments

Google MediaPipe team for facial landmark detection
OpenCV community for computer vision tools
Pygame developers for UI framework
Research participants who provided valuable feedback

