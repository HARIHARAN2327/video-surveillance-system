# Video Surveillance Intruder Detection System

A comprehensive AI-powered video surveillance system that detects intruders using YOLOv8, provides real-time alerts, and offers a web dashboard for monitoring.

## Features

- **Real-time Video Processing**: Capture video from webcam or IP camera
- **AI-Powered Detection**: YOLOv8 model for human detection
- **Motion Detection**: Advanced motion detection algorithms
- **Intrusion Alerts**: Screen notifications, sound alerts, and email/SMS notifications
- **Event Logging**: SQLite database for storing all events and snapshots
- **Web Dashboard**: React-based frontend for live monitoring
- **RESTful API**: Flask backend with comprehensive endpoints
- **Real-time Updates**: WebSocket integration for live feed

## Project Structure

```
video_surveillance_system/
├── backend/
│   ├── __init__.py
│   ├── app.py                 # Flask application
│   ├── camera.py              # Camera management
│   ├── detector.py            # YOLOv8 detection logic
│   ├── motion_detector.py     # Motion detection
│   ├── alert_system.py        # Alert management
│   ├── database.py            # Database operations
│   └── config.py              # Configuration
├── frontend/
│   ├── index.html             # Main dashboard
│   ├── styles.css             # Styling
│   ├── script.js              # Frontend logic
│   └── assets/                # Images and icons
├── models/                    # YOLOv8 model files
├── snapshots/                 # Intruder snapshots
├── logs/                      # System logs
├── database/                  # SQLite database
├── requirements.txt           # Python dependencies
└── README.md                 # This file
```

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd video_surveillance_system
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Download YOLOv8 model**
   ```bash
   python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
   ```

4. **Configure the system**
   - Edit `backend/config.py` with your camera settings
   - Configure email/SMS settings in `backend/alert_system.py`

## Usage

1. **Start the backend server**
   ```bash
   cd backend
   python app.py
   ```

2. **Open the web dashboard**
   - Navigate to `http://localhost:5000` in your browser
   - The dashboard will show live video feed and alerts

3. **Monitor the system**
   - View real-time video feed
   - Check intrusion alerts
   - Review event logs
   - Download snapshots

## Configuration

### Camera Settings
- **Webcam**: Set `camera_source = 0` for default webcam
- **IP Camera**: Set `camera_source = "rtsp://username:password@ip:port/stream"`

### Alert Settings
- **Email**: Configure SMTP settings for email notifications
- **SMS**: Set up SMS gateway credentials
- **Sound**: Enable/disable audio alerts

### Detection Settings
- **Confidence Threshold**: Adjust detection sensitivity
- **Restricted Zones**: Define areas of interest
- **Motion Sensitivity**: Configure motion detection parameters

## API Endpoints

- `GET /api/status` - System status
- `GET /api/events` - List all events
- `GET /api/snapshots` - List all snapshots
- `POST /api/start` - Start surveillance
- `POST /api/stop` - Stop surveillance
- `GET /api/live-feed` - Live video stream

## Security Features

- **Authentication**: Basic HTTP authentication for API access
- **Logging**: Comprehensive event logging
- **Snapshot Storage**: Automatic intruder image capture
- **Alert System**: Multiple notification channels

## Troubleshooting

1. **Camera not working**: Check camera permissions and connection
2. **Detection issues**: Verify YOLOv8 model is downloaded
3. **Performance issues**: Adjust video resolution and frame rate
4. **Database errors**: Check SQLite file permissions

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions, please open an issue in the repository.

