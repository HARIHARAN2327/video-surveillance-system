"""
Main Flask Application for Video Surveillance System
"""

import os
import time
import logging
import threading
import cv2  # type: ignore
import numpy as np  # type: ignore
from flask import Flask, send_from_directory, Response, jsonify, request, send_file  # type: ignore
from flask_cors import CORS
from flask_socketio import SocketIO, emit  # type: ignore
import config
from camera import CameraManager
from detector import IntruderDetector
from motion_detector import MotionDetector
from alert_system import alert_system
from database import db

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    handlers=[
        logging.FileHandler(os.path.join(config.LOG_PATH, 'app.log')),
        logging.StreamHandler()
    ]
)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = config.API_KEY
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Global system state
system_state = {
    'is_running': False,
    'is_recording': False,
    'camera_connected': False,
    'detector_ready': False,
    'last_frame_time': 0,
    'fps': 0,
    'total_frames': 0
}

# Global instances
camera_manager = None
intruder_detector = None
motion_detector = None
current_frame = None
frame_lock = threading.Lock()

def initialize_system():
    """Initialize the surveillance system"""
    global camera_manager, intruder_detector, motion_detector
    
    try:
        # Initialize camera manager
        camera_manager = CameraManager()
        if camera_manager.test_camera():
            system_state['camera_connected'] = True
            logging.info("Camera initialized successfully")
        else:
            logging.error("Failed to initialize camera")
            return False
        
        # Initialize intruder detector
        intruder_detector = IntruderDetector()
        if intruder_detector.is_model_ready():
            system_state['detector_ready'] = True
            logging.info("Intruder detector initialized successfully")
        else:
            logging.warning("Intruder detector not ready, continuing without AI detection")
        
        # Initialize motion detector
        motion_detector = MotionDetector()
        logging.info("Motion detector initialized successfully")
        
        # Send system alert
        alert_system.send_system_alert("Surveillance system initialized successfully", "info")
        
        return True
        
    except Exception as e:
        logging.error(f"Failed to initialize system: {e}")
        alert_system.send_system_alert(f"System initialization failed: {e}", "critical")
        return False

def process_frame(frame):
    """Process a frame through detection and motion analysis"""
    global current_frame, system_state
    
    if frame is None:
        return
    
    try:
        start_time = time.time()
        
        # Update current frame
        with frame_lock:
            current_frame = frame.copy()
        
        # Process motion detection
        motion_result = motion_detector.detect_motion(frame)
        
        # Process AI detection if ready
        detection_result = {'detections': [], 'violations': [], 'alerts': []}
        if intruder_detector and intruder_detector.is_model_ready():
            detection_result = intruder_detector.process_frame(frame)
        
        # Send alerts
        if detection_result['alerts']:
            for alert in detection_result['alerts']:
                if alert['type'] == 'intrusion':
                    alert_system.send_intrusion_alert(
                        alert['detections'], 
                        alert.get('violations', [])
                    )
        
        # Send motion alerts for significant motion
        if motion_result['motion_detected'] and motion_result['confidence'] > 0.3:
            alert_system.send_motion_alert(motion_result)
        
        # Update system state
        processing_time = time.time() - start_time
        system_state['fps'] = 1.0 / processing_time if processing_time > 0 else 0
        system_state['total_frames'] += 1
        system_state['last_frame_time'] = time.time()
        
        # Emit real-time updates via WebSocket
        socketio.emit('frame_processed', {
            'fps': system_state['fps'],
            'motion_detected': motion_result['motion_detected'],
            'detections': len(detection_result['detections']),
            'timestamp': time.time()
        })
        
    except Exception as e:
        logging.error(f"Error processing frame: {e}")

def start_surveillance():
    """Start the surveillance system"""
    global system_state
    
    if system_state['is_running']:
        logging.warning("Surveillance already running")
        return False
    
    try:
        # Start camera capture
        if camera_manager.start_capture(callback=process_frame):
            system_state['is_running'] = True
            system_state['is_recording'] = True
            
            # Send system alert
            alert_system.send_system_alert("Surveillance system started", "info")
            
            logging.info("Surveillance system started successfully")
            return True
        else:
            logging.error("Failed to start camera capture")
            return False
            
    except Exception as e:
        logging.error(f"Failed to start surveillance: {e}")
        alert_system.send_system_alert(f"Failed to start surveillance: {e}", "critical")
        return False

def stop_surveillance():
    """Stop the surveillance system"""
    global system_state
    
    if not system_state['is_running']:
        logging.warning("Surveillance not running")
        return False
    
    try:
        # Stop camera capture
        if camera_manager:
            camera_manager.stop_capture()
        
        system_state['is_running'] = False
        system_state['is_recording'] = False
        
        # Send system alert
        alert_system.send_system_alert("Surveillance system stopped", "info")
        
        logging.info("Surveillance system stopped successfully")
        return True
        
    except Exception as e:
        logging.error(f"Failed to stop surveillance: {e}")
        return False

def generate_frames():
    """Generate video frames for streaming"""
    while system_state['is_running']:
        try:
            with frame_lock:
                if current_frame is not None:
                    # Draw detections if available
                    frame_to_send = current_frame.copy()
                    
                    if intruder_detector and intruder_detector.is_model_ready():
                        # Get latest detection results
                        detection_result = intruder_detector.process_frame(current_frame)
                        frame_to_send = intruder_detector.draw_detections(
                            frame_to_send, 
                            detection_result['detections'],
                            detection_result['violations']
                        )
                    
                    # Draw motion areas
                    if motion_detector:
                        motion_result = motion_detector.detect_motion(current_frame)
                        frame_to_send = motion_detector.draw_motion_areas(
                            frame_to_send, 
                            motion_result['motion_areas']
                        )
                    
                    # Encode frame
                    ret, buffer = cv2.imencode('.jpg', frame_to_send, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    if ret:
                        frame_data = buffer.tobytes()
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + frame_data + b'\r\n')
            
            time.sleep(1.0 / config.CAMERA_FPS)
            
        except Exception as e:
            logging.error(f"Error generating frame: {e}")
            time.sleep(0.1)

# Flask Routes

@app.route('/')
def index():
    """Main dashboard page"""
    return send_from_directory('../frontend', 'index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static files from frontend directory"""
    return send_from_directory('../frontend', filename)

@app.route('/api/status')
def get_status():
    """Get system status"""
    try:
        status = {
            'system': system_state.copy(),
            'camera': camera_manager.get_camera_info() if camera_manager else {},
            'detector': intruder_detector.get_detection_stats() if intruder_detector else {},
            'motion': motion_detector.get_motion_stats() if motion_detector else {},
            'alerts': alert_system.get_alert_stats(),
            'database': db.get_statistics()
        }
        return jsonify(status)
    except Exception as e:
        logging.error(f"Error getting status: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/start', methods=['POST'])
def start_system():
    """Start surveillance system"""
    try:
        if start_surveillance():
            return jsonify({'success': True, 'message': 'Surveillance started'})
        else:
            return jsonify({'success': False, 'message': 'Failed to start surveillance'}), 500
    except Exception as e:
        logging.error(f"Error starting system: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/stop', methods=['POST'])
def stop_system():
    """Stop surveillance system"""
    try:
        if stop_surveillance():
            return jsonify({'success': True, 'message': 'Surveillance stopped'})
        else:
            return jsonify({'success': False, 'message': 'Failed to stop surveillance'}), 500
    except Exception as e:
        logging.error(f"Error stopping system: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/events')
def get_events():
    """Get events from database"""
    try:
        limit = request.args.get('limit', 100, type=int)
        event_type = request.args.get('type', None)
        events = db.get_events(limit=limit, event_type=event_type)
        return jsonify({'events': events})
    except Exception as e:
        logging.error(f"Error getting events: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/snapshots')
def get_snapshots():
    """Get snapshots from database"""
    try:
        limit = request.args.get('limit', 50, type=int)
        snapshots = db.get_snapshots(limit=limit)
        return jsonify({'snapshots': snapshots})
    except Exception as e:
        logging.error(f"Error getting snapshots: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/alerts')
def get_alerts():
    """Get alerts from database"""
    try:
        limit = request.args.get('limit', 50, type=int)
        acknowledged = request.args.get('acknowledged', None)
        if acknowledged is not None:
            acknowledged = acknowledged.lower() == 'true'
        
        alerts = db.get_alerts(limit=limit, acknowledged=acknowledged)
        return jsonify({'alerts': alerts})
    except Exception as e:
        logging.error(f"Error getting alerts: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/alerts/<int:alert_id>/acknowledge', methods=['POST'])
def acknowledge_alert(alert_id):
    """Acknowledge an alert"""
    try:
        if db.acknowledge_alert(alert_id):
            return jsonify({'success': True, 'message': 'Alert acknowledged'})
        else:
            return jsonify({'success': False, 'message': 'Failed to acknowledge alert'}), 500
    except Exception as e:
        logging.error(f"Error acknowledging alert: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/snapshots/<int:snapshot_id>/download')
def download_snapshot(snapshot_id):
    """Download a snapshot"""
    try:
        # Get snapshot info from database
        snapshots = db.get_snapshots(limit=1000)  # Get all to find the one we want
        snapshot = next((s for s in snapshots if s['id'] == snapshot_id), None)
        
        if not snapshot:
            return jsonify({'error': 'Snapshot not found'}), 404
        
        filepath = snapshot['filepath']
        if not os.path.exists(filepath):
            return jsonify({'error': 'Snapshot file not found'}), 404
        
        return send_file(filepath, as_attachment=True)
        
    except Exception as e:
        logging.error(f"Error downloading snapshot: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/camera/settings', methods=['GET', 'PUT'])
def camera_settings():
    """Get or update camera settings"""
    try:
        if request.method == 'GET':
            if camera_manager:
                return jsonify(camera_manager.get_camera_info())
            else:
                return jsonify({'error': 'Camera not initialized'}), 500
        
        elif request.method == 'PUT':
            data = request.get_json()
            
            if not camera_manager:
                return jsonify({'error': 'Camera not initialized'}), 500
            
            # Update camera properties
            if 'brightness' in data:
                camera_manager.adjust_brightness(data['brightness'])
            if 'contrast' in data:
                camera_manager.adjust_contrast(data['contrast'])
            if 'saturation' in data:
                camera_manager.adjust_saturation(data['saturation'])
            
            return jsonify({'success': True, 'message': 'Camera settings updated'})
            
    except Exception as e:
        logging.error(f"Error with camera settings: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/detector/settings', methods=['GET', 'PUT'])
def detector_settings():
    """Get or update detector settings"""
    try:
        if request.method == 'GET':
            if intruder_detector:
                return jsonify(intruder_detector.get_detection_stats())
            else:
                return jsonify({'error': 'Detector not initialized'}), 500
        
        elif request.method == 'PUT':
            data = request.get_json()
            
            if not intruder_detector:
                return jsonify({'error': 'Detector not initialized'}), 500
            
            # Update detector properties
            if 'confidence_threshold' in data:
                intruder_detector.update_confidence_threshold(data['confidence_threshold'])
            
            return jsonify({'success': True, 'message': 'Detector settings updated'})
            
    except Exception as e:
        logging.error(f"Error with detector settings: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/motion/settings', methods=['GET', 'PUT'])
def motion_settings():
    """Get or update motion detection settings"""
    try:
        if request.method == 'GET':
            if motion_detector:
                return jsonify(motion_detector.get_motion_stats())
            else:
                return jsonify({'error': 'Motion detector not initialized'}), 500
        
        elif request.method == 'PUT':
            data = request.get_json()
            
            if not motion_detector:
                return jsonify({'error': 'Motion detector not initialized'}), 500
            
            # Update motion detector properties
            if 'threshold' in data:
                motion_detector.update_threshold(data['threshold'])
            if 'min_area' in data:
                motion_detector.update_min_area(data['min_area'])
            
            return jsonify({'success': True, 'message': 'Motion detector settings updated'})
            
    except Exception as e:
        logging.error(f"Error with motion detector settings: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/alerts/settings', methods=['GET', 'PUT'])
def alert_settings():
    """Get or update alert system settings"""
    try:
        if request.method == 'GET':
            return jsonify(alert_system.get_alert_stats())
        
        elif request.method == 'PUT':
            data = request.get_json()
            
            # Update alert settings
            if 'enable_email' in data:
                alert_system.enable_alerts('email', data['enable_email'])
            if 'enable_sound' in data:
                alert_system.enable_alerts('sound', data['enable_sound'])
            if 'enable_screen' in data:
                alert_system.enable_alerts('screen', data['enable_screen'])
            
            return jsonify({'success': True, 'message': 'Alert settings updated'})
            
    except Exception as e:
        logging.error(f"Error with alert settings: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/system/cleanup', methods=['POST'])
def system_cleanup():
    """Clean up old database records"""
    try:
        days = request.args.get('days', 30, type=int)
        db.cleanup_old_records(days)
        return jsonify({'success': True, 'message': f'Cleaned up records older than {days} days'})
    except Exception as e:
        logging.error(f"Error during system cleanup: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/system/reset', methods=['POST'])
def system_reset():
    """Reset system statistics"""
    try:
        if intruder_detector:
            intruder_detector.reset_stats()
        if motion_detector:
            motion_detector.reset_stats()
        
        return jsonify({'success': True, 'message': 'System statistics reset'})
    except Exception as e:
        logging.error(f"Error resetting system: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/video_feed')
def video_feed():
    """Video streaming route"""
    return Response(generate_frames(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

# WebSocket events

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logging.info("Client connected via WebSocket")
    emit('status', {'message': 'Connected to surveillance system'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logging.info("Client disconnected from WebSocket")

@socketio.on('get_status')
def handle_get_status():
    """Handle status request"""
    try:
        status = {
            'system': system_state.copy(),
            'camera': camera_manager.get_camera_info() if camera_manager else {},
            'detector': intruder_detector.get_detection_stats() if intruder_detector else {},
            'motion': motion_detector.get_motion_stats() if motion_detector else {},
            'alerts': alert_system.get_alert_stats()
        }
        emit('status_update', status)
    except Exception as e:
        logging.error(f"Error sending status update: {e}")
        emit('error', {'message': str(e)})

# Error handlers

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

# Main execution

if __name__ == '__main__':
    try:
        # Initialize system
        if initialize_system():
            logging.info("System initialized successfully")
            
            # Auto-start surveillance so the video feed is immediately available
            try:
                start_surveillance()
            except Exception as e:
                logging.error(f"Auto-start failed: {e}")
            
            # Start Flask app
            socketio.run(app, 
                        host=config.HOST, 
                        port=config.PORT, 
                        debug=config.DEBUG,
                        allow_unsafe_werkzeug=True)
        else:
            logging.error("Failed to initialize system")
            exit(1)
            
    except KeyboardInterrupt:
        logging.info("Shutting down system...")
        stop_surveillance()
        if alert_system:
            alert_system.shutdown()
        logging.info("System shutdown complete")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        exit(1)
