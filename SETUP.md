# Video Surveillance System - Setup Guide

This guide will walk you through setting up and running the Video Surveillance Intruder Detection System.

## Prerequisites

### System Requirements
- **Operating System**: Windows 10/11, macOS, or Linux
- **Python**: Python 3.8 or higher
- **RAM**: Minimum 4GB, recommended 8GB+
- **Storage**: At least 2GB free space
- **Camera**: Webcam or IP camera
- **Internet**: Required for initial setup and YOLO model download

### Hardware Requirements
- **Camera**: USB webcam or IP camera with RTSP support
- **GPU**: Optional but recommended for better performance (CUDA-compatible)

## Installation Steps

### 1. Clone or Download the Project
```bash
# If using git
git clone <repository-url>
cd video_surveillance_system

# Or download and extract the ZIP file
# Navigate to the extracted folder
```

### 2. Install Python Dependencies
```bash
# Install required packages
pip install -r requirements.txt

# If you encounter permission issues on Linux/Mac:
pip install --user -r requirements.txt

# For Windows users, you might need:
python -m pip install -r requirements.txt
```

### 3. Download YOLOv8 Model
The system will automatically download the YOLOv8 model on first run, but you can pre-download it:
```bash
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
```

### 4. Configure the System
Edit `backend/config.py` to customize your settings:

```python
# Camera Configuration
CAMERA_SOURCE = 0  # 0 for default webcam, or RTSP URL for IP camera
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30

# Email Alerts (Optional)
EMAIL_USERNAME = "your_email@gmail.com"
EMAIL_PASSWORD = "your_app_password"  # Use app-specific password
RECIPIENT_EMAIL = "admin@company.com"
```

## Running the System

### Quick Start
```bash
# Run the startup script
python start.py
```

### Manual Start
```bash
# Navigate to backend directory
cd backend

# Start the Flask application
python app.py
```

### Access the Dashboard
1. Open your web browser
2. Navigate to `http://localhost:5000`
3. The dashboard will show the live video feed and system status

## Configuration Options

### Camera Settings
- **Webcam**: Set `CAMERA_SOURCE = 0` for default webcam
- **IP Camera**: Set `CAMERA_SOURCE = "rtsp://username:password@ip:port/stream"`
- **Multiple Cameras**: Change the number (0, 1, 2, etc.)

### Detection Settings
- **Confidence Threshold**: Adjust sensitivity (0.1 - 1.0)
- **Motion Sensitivity**: Configure motion detection parameters
- **Restricted Zones**: Define areas of interest

### Alert Settings
- **Email Alerts**: Configure SMTP settings
- **Sound Alerts**: Enable/disable audio notifications
- **Screen Alerts**: Show console notifications

## Troubleshooting

### Common Issues

#### 1. Camera Not Working
**Symptoms**: "Failed to initialize camera" error
**Solutions**:
- Check camera permissions
- Ensure camera is not being used by another application
- Try different camera index (0, 1, 2)
- For IP cameras, verify network connectivity

#### 2. YOLO Model Issues
**Symptoms**: "Model not loaded" warning
**Solutions**:
- Check internet connection
- Verify sufficient disk space
- Try manual download: `python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"`

#### 3. Import Errors
**Symptoms**: ModuleNotFoundError
**Solutions**:
- Verify Python version (3.8+)
- Reinstall dependencies: `pip install -r requirements.txt`
- Check virtual environment if using one

#### 4. Performance Issues
**Symptoms**: Low FPS, laggy video
**Solutions**:
- Reduce video resolution in config
- Lower FPS setting
- Use GPU acceleration if available
- Close other resource-intensive applications

### Performance Optimization

#### For Better Performance:
1. **Reduce Resolution**: Set `CAMERA_WIDTH = 320` and `CAMERA_HEIGHT = 240`
2. **Lower FPS**: Set `CAMERA_FPS = 15`
3. **GPU Acceleration**: Install CUDA version of PyTorch if you have NVIDIA GPU
4. **Model Size**: Use `yolov8n.pt` (nano) instead of larger models

#### For Better Detection:
1. **Increase Confidence**: Set `CONFIDENCE_THRESHOLD = 0.7`
2. **Adjust Motion Threshold**: Lower `MOTION_THRESHOLD` for more sensitive detection
3. **Fine-tune Restricted Zones**: Define specific areas of interest

## Testing the System

### Run System Tests
```bash
python test_system.py
```

This will test:
- Module imports
- Camera functionality
- YOLO model loading
- Database operations
- Flask application

### Manual Testing
1. **Camera Test**: Check if video feed appears
2. **Motion Detection**: Move in front of camera
3. **AI Detection**: Walk in front of camera to test person detection
4. **Alerts**: Verify notifications appear

## Security Considerations

### Network Security
- **Firewall**: Restrict access to the application port
- **Authentication**: Consider adding login system for production use
- **HTTPS**: Use SSL certificates for production deployment

### Data Privacy
- **Snapshots**: Review and delete old snapshots regularly
- **Logs**: Monitor log files for sensitive information
- **Database**: Secure database access and backup regularly

## Maintenance

### Regular Tasks
1. **Clean Old Data**: Use `/api/system/cleanup` endpoint
2. **Monitor Logs**: Check `logs/` directory for errors
3. **Update Dependencies**: Keep packages updated
4. **Backup Database**: Regular database backups

### System Updates
```bash
# Update dependencies
pip install --upgrade -r requirements.txt

# Restart the system after updates
```

## Advanced Configuration

### Custom Models
You can use different YOLO models:
```python
# In config.py
MODEL_PATH = "yolov8s.pt"  # Small model
MODEL_PATH = "yolov8m.pt"  # Medium model
MODEL_PATH = "yolov8l.pt"  # Large model
MODEL_PATH = "yolov8x.pt"  # Extra large model
```

### Multiple Cameras
To support multiple cameras, modify the camera manager:
```python
# Create multiple camera instances
camera1 = CameraManager(camera_source=0)
camera2 = CameraManager(camera_source=1)
```

### Custom Alert Systems
Extend the alert system for:
- SMS notifications
- Slack/Discord integration
- Custom webhook endpoints

## Support and Troubleshooting

### Getting Help
1. **Check Logs**: Review `logs/` directory for error messages
2. **Run Tests**: Use `test_system.py` to identify issues
3. **Check Configuration**: Verify settings in `config.py`
4. **System Requirements**: Ensure your system meets requirements

### Common Error Messages
- **"Camera not found"**: Check camera connection and permissions
- **"Model download failed"**: Verify internet connection and disk space
- **"Database error"**: Check file permissions and disk space
- **"Port already in use"**: Change port in config or stop conflicting services

## Production Deployment

### For Production Use:
1. **Use Production Server**: Deploy with Gunicorn or uWSGI
2. **Environment Variables**: Use `.env` files for configuration
3. **Logging**: Configure proper log rotation and monitoring
4. **Monitoring**: Set up system monitoring and alerting
5. **Backup**: Implement automated backup solutions

### Docker Deployment
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "backend/app.py"]
```

## License and Legal

This system is for educational and personal use. Ensure compliance with:
- Local privacy laws
- Camera surveillance regulations
- Data protection requirements
- Network security policies

---

**Need Help?** Check the logs, run the test script, and review this guide. For additional support, refer to the project documentation or create an issue in the repository.
