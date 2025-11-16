"""
Configuration file for Video Surveillance System
"""

import os

# Camera Configuration
CAMERA_SOURCE = 0  # 0 for default webcam, or RTSP URL for IP camera
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30

# Detection Configuration
CONFIDENCE_THRESHOLD = 0.5
NMS_THRESHOLD = 0.4
MODEL_PATH = "yolov8n.pt"  # YOLOv8 nano model
CLASSES_TO_DETECT = [0]  # 0 = person class in COCO dataset

# Motion Detection Configuration
MOTION_THRESHOLD = 25
MOTION_MIN_AREA = 500
MOTION_HISTORY = 10

# Alert Configuration
ENABLE_EMAIL_ALERTS = True
ENABLE_SOUND_ALERTS = True
ENABLE_SCREEN_ALERTS = True
ALERT_COOLDOWN = 30  # seconds between alerts

# Email Configuration
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EMAIL_USERNAME = "your_email@gmail.com"
EMAIL_PASSWORD = "your_app_password"
RECIPIENT_EMAIL = "admin@company.com"

# Database Configuration
DATABASE_PATH = "../database/surveillance.db"
SNAPSHOT_PATH = "../snapshots/"
LOG_PATH = "../logs/"

# Web Server Configuration
HOST = "0.0.0.0"
PORT = 5000
DEBUG = False

# Security Configuration
API_KEY = "your_secret_api_key_here"
ENABLE_AUTH = True

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Restricted Zone Configuration (percentage of frame)
RESTRICTED_ZONES = [
    {
        "name": "Main Entrance",
        "x1": 0.1,  # 10% from left
        "y1": 0.1,  # 10% from top
        "x2": 0.9,  # 90% from left
        "y2": 0.9,  # 90% from top
        "sensitivity": "high"
    }
]

# Create directories if they don't exist
def ensure_directories():
    """Create necessary directories if they don't exist"""
    directories = [
        os.path.dirname(DATABASE_PATH),
        SNAPSHOT_PATH,
        LOG_PATH
    ]
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)

# Initialize directories
ensure_directories()
