"""
Camera management for Video Surveillance System
"""

import cv2
import numpy as np
import threading
import time
import logging
from typing import Optional, Callable, Tuple
import config

class CameraManager:
    """Manages video capture from webcam or IP camera"""
    
    def __init__(self, camera_source: int = None, width: int = None, height: int = None, fps: int = None):
        self.camera_source = camera_source or config.CAMERA_SOURCE
        self.width = width or config.CAMERA_WIDTH
        self.height = height or config.CAMERA_HEIGHT
        self.fps = fps or config.CAMERA_FPS
        
        self.cap = None
        self.is_running = False
        self.current_frame = None
        self.frame_lock = threading.Lock()
        self.callback = None
        
        # Camera properties
        self.brightness = 0
        self.contrast = 0
        self.saturation = 0
        self.hue = 0
        
        # Error handling
        self.connection_attempts = 0
        self.max_connection_attempts = 5
        self.reconnection_delay = 5
        
        logging.info(f"Camera manager initialized with source: {self.camera_source}")
    
    def connect(self) -> bool:
        """Connect to camera"""
        try:
            if isinstance(self.camera_source, str):
                # IP camera
                self.cap = cv2.VideoCapture(self.camera_source)
            else:
                # Webcam
                self.cap = cv2.VideoCapture(self.camera_source)
            
            if not self.cap.isOpened():
                raise Exception("Failed to open camera")
            
            # Set camera properties
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.cap.set(cv2.CAP_PROP_FPS, self.fps)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            # Get actual camera properties
            self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            self.fps = int(self.cap.get(cv2.CAP_PROP_FPS))
            
            # Get camera settings
            self.brightness = self.cap.get(cv2.CAP_PROP_BRIGHTNESS)
            self.contrast = self.cap.get(cv2.CAP_PROP_CONTRAST)
            self.saturation = self.cap.get(cv2.CAP_PROP_SATURATION)
            self.hue = self.cap.get(cv2.CAP_PROP_HUE)
            
            logging.info(f"Camera connected successfully: {self.width}x{self.height} @ {self.fps}fps")
            self.connection_attempts = 0
            return True
            
        except Exception as e:
            self.connection_attempts += 1
            logging.error(f"Failed to connect to camera (attempt {self.connection_attempts}): {e}")
            
            if self.connection_attempts < self.max_connection_attempts:
                logging.info(f"Retrying connection in {self.reconnection_delay} seconds...")
                time.sleep(self.reconnection_delay)
                return self.connect()
            else:
                logging.error("Max connection attempts reached. Camera connection failed.")
                return False
    
    def disconnect(self):
        """Disconnect from camera"""
        if self.cap:
            self.cap.release()
            self.cap = None
            self.is_running = False
            logging.info("Camera disconnected")
    
    def start_capture(self, callback: Callable = None):
        """Start continuous frame capture"""
        if not self.cap or not self.cap.isOpened():
            if not self.connect():
                return False
        
        self.callback = callback
        self.is_running = True
        
        # Start capture thread
        capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        capture_thread.start()
        
        logging.info("Camera capture started")
        return True
    
    def stop_capture(self):
        """Stop continuous frame capture"""
        self.is_running = False
        logging.info("Camera capture stopped")
    
    def _capture_loop(self):
        """Main capture loop running in separate thread"""
        frame_count = 0
        start_time = time.time()
        
        while self.is_running:
            try:
                if not self.cap or not self.cap.isOpened():
                    logging.warning("Camera connection lost, attempting to reconnect...")
                    if not self.connect():
                        time.sleep(1)
                        continue
                
                ret, frame = self.cap.read()
                
                if not ret:
                    logging.warning("Failed to read frame from camera")
                    time.sleep(0.1)
                    continue
                
                # Update current frame
                with self.frame_lock:
                    self.current_frame = frame.copy()
                
                # Call callback if provided
                if self.callback:
                    try:
                        self.callback(frame)
                    except Exception as e:
                        logging.error(f"Error in camera callback: {e}")
                
                # Calculate and log FPS
                frame_count += 1
                if frame_count % 100 == 0:
                    elapsed_time = time.time() - start_time
                    actual_fps = frame_count / elapsed_time
                    logging.debug(f"Actual FPS: {actual_fps:.2f}")
                
                # Control frame rate
                time.sleep(1.0 / self.fps)
                
            except Exception as e:
                logging.error(f"Error in capture loop: {e}")
                time.sleep(1)
    
    def get_frame(self) -> Optional[np.ndarray]:
        """Get current frame"""
        with self.frame_lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
            return None
    
    def capture_single_frame(self) -> Optional[np.ndarray]:
        """Capture a single frame"""
        if not self.cap or not self.cap.isOpened():
            if not self.connect():
                return None
        
        ret, frame = self.cap.read()
        if ret:
            return frame
        return None
    
    def set_camera_property(self, property_id: int, value: float) -> bool:
        """Set camera property"""
        if self.cap and self.cap.isOpened():
            return self.cap.set(property_id, value)
        return False
    
    def get_camera_property(self, property_id: int) -> float:
        """Get camera property"""
        if self.cap and self.cap.isOpened():
            return self.cap.get(property_id)
        return 0.0
    
    def adjust_brightness(self, value: float):
        """Adjust camera brightness"""
        if self.set_camera_property(cv2.CAP_PROP_BRIGHTNESS, value):
            self.brightness = value
            logging.info(f"Brightness adjusted to: {value}")
    
    def adjust_contrast(self, value: float):
        """Adjust camera contrast"""
        if self.set_camera_property(cv2.CAP_PROP_CONTRAST, value):
            self.contrast = value
            logging.info(f"Contrast adjusted to: {value}")
    
    def adjust_saturation(self, value: float):
        """Adjust camera saturation"""
        if self.set_camera_property(cv2.CAP_PROP_SATURATION, value):
            self.saturation = value
            logging.info(f"Saturation adjusted to: {value}")
    
    def get_camera_info(self) -> dict:
        """Get camera information"""
        info = {
            'source': self.camera_source,
            'width': self.width,
            'height': self.height,
            'fps': self.fps,
            'brightness': self.brightness,
            'contrast': self.contrast,
            'saturation': self.saturation,
            'hue': self.hue,
            'is_connected': self.cap is not None and self.cap.isOpened(),
            'is_capturing': self.is_running
        }
        return info
    
    def test_camera(self) -> bool:
        """Test camera functionality"""
        try:
            if not self.connect():
                return False
            
            # Capture a test frame
            ret, frame = self.cap.read()
            if not ret:
                logging.error("Failed to capture test frame")
                return False
            
            # Check frame dimensions
            if frame.shape[0] == 0 or frame.shape[1] == 0:
                logging.error("Invalid frame dimensions")
                return False
            
            logging.info("Camera test successful")
            return True
            
        except Exception as e:
            logging.error(f"Camera test failed: {e}")
            return False
        finally:
            self.disconnect()
    
    def __del__(self):
        """Cleanup on destruction"""
        self.disconnect()

class IPCameraManager(CameraManager):
    """Specialized manager for IP cameras"""
    
    def __init__(self, rtsp_url: str, username: str = None, password: str = None, **kwargs):
        # Construct RTSP URL with credentials if provided
        if username and password:
            # Parse URL and insert credentials
            if 'rtsp://' in rtsp_url:
                url_parts = rtsp_url.split('://')
                protocol = url_parts[0]
                rest = url_parts[1]
                if '@' not in rest:
                    rtsp_url = f"{protocol}://{username}:{password}@{rest}"
        
        super().__init__(camera_source=rtsp_url, **kwargs)
        self.rtsp_url = rtsp_url
        self.username = username
        self.password = password
        
        # IP camera specific settings
        self.connection_timeout = 10
        self.buffer_size = 1024 * 1024  # 1MB buffer
        
        logging.info(f"IP Camera manager initialized for: {rtsp_url}")
    
    def connect(self) -> bool:
        """Connect to IP camera with specific settings"""
        try:
            self.cap = cv2.VideoCapture(self.rtsp_url)
            
            if not self.cap.isOpened():
                raise Exception("Failed to open IP camera")
            
            # Set IP camera specific properties
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, self.buffer_size)
            self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'H264'))
            
            # Set camera properties
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.cap.set(cv2.CAP_PROP_FPS, self.fps)
            
            # Get actual properties
            self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            self.fps = int(self.cap.get(cv2.CAP_PROP_FPS))
            
            logging.info(f"IP Camera connected: {self.width}x{self.height} @ {self.fps}fps")
            return True
            
        except Exception as e:
            logging.error(f"Failed to connect to IP camera: {e}")
            return False
    
    def get_connection_status(self) -> dict:
        """Get detailed connection status"""
        status = self.get_camera_info()
        status.update({
            'rtsp_url': self.rtsp_url,
            'connection_timeout': self.connection_timeout,
            'buffer_size': self.buffer_size
        })
        return status
