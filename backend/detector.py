"""
YOLOv8 Detection Module for Video Surveillance System
"""

import cv2
import numpy as np
import time
import logging
from typing import List, Dict, Tuple, Optional
from ultralytics import YOLO
import config

class IntruderDetector:
    """YOLOv8-based intruder detection system"""
    
    def __init__(self, model_path: str = None, confidence_threshold: float = None):
        self.model_path = model_path or config.MODEL_PATH
        self.confidence_threshold = confidence_threshold or config.CONFIDENCE_THRESHOLD
        self.nms_threshold = config.NMS_THRESHOLD
        self.classes_to_detect = config.CLASSES_TO_DETECT
        
        # Initialize YOLO model
        self.model = None
        self.is_loaded = False
        
        # Detection state
        self.last_detection_time = 0
        self.detection_cooldown = config.ALERT_COOLDOWN
        self.consecutive_detections = 0
        self.min_consecutive_detections = 3
        
        # Performance metrics
        self.fps = 0
        self.detection_count = 0
        self.processing_times = []
        
        # Load model
        self._load_model()
        
        logging.info("Intruder detector initialized")
    
    def _load_model(self):
        """Load YOLOv8 model"""
        try:
            logging.info(f"Loading YOLOv8 model from: {self.model_path}")
            self.model = YOLO(self.model_path)
            self.is_loaded = True
            logging.info("YOLOv8 model loaded successfully")
            
        except Exception as e:
            logging.error(f"Failed to load YOLOv8 model: {e}")
            self.is_loaded = False
    
    def detect_objects(self, frame: np.ndarray) -> List[Dict]:
        """Detect objects in the frame using YOLOv8"""
        if not self.is_loaded or self.model is None:
            logging.warning("Model not loaded, skipping detection")
            return []
        
        try:
            start_time = time.time()
            
            # Run YOLOv8 inference
            results = self.model(frame, verbose=False)
            
            # Process results
            detections = []
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        # Get box coordinates
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                        
                        # Get confidence and class
                        confidence = float(box.conf[0].cpu().numpy())
                        class_id = int(box.cls[0].cpu().numpy())
                        
                        # Check if it's a class we want to detect
                        if class_id in self.classes_to_detect and confidence >= self.confidence_threshold:
                            detection = {
                                'bbox': (x1, y1, x2, y2),
                                'confidence': confidence,
                                'class_id': class_id,
                                'class_name': self._get_class_name(class_id),
                                'center': ((x1 + x2) // 2, (y1 + y2) // 2)
                            }
                            detections.append(detection)
            
            # Calculate processing time
            processing_time = time.time() - start_time
            self.processing_times.append(processing_time)
            
            # Keep only recent processing times for FPS calculation
            if len(self.processing_times) > 30:
                self.processing_times.pop(0)
            
            # Update FPS
            if self.processing_times:
                avg_processing_time = np.mean(self.processing_times)
                self.fps = 1.0 / avg_processing_time if avg_processing_time > 0 else 0
            
            return detections
            
        except Exception as e:
            logging.error(f"Error during object detection: {e}")
            return []
    
    def _get_class_name(self, class_id: int) -> str:
        """Get class name from class ID"""
        class_names = {
            0: 'person',
            1: 'bicycle',
            2: 'car',
            3: 'motorcycle',
            5: 'bus',
            7: 'truck'
        }
        return class_names.get(class_id, f'class_{class_id}')
    
    def check_restricted_zones(self, detections: List[Dict], frame_shape: Tuple[int, int]) -> List[Dict]:
        """Check if detections are in restricted zones"""
        restricted_zone_violations = []
        
        for detection in detections:
            center_x, center_y = detection['center']
            frame_height, frame_width = frame_shape[:2]
            
            # Normalize coordinates to percentages
            center_x_pct = center_x / frame_width
            center_y_pct = center_y / frame_height
            
            # Check each restricted zone
            for zone in config.RESTRICTED_ZONES:
                if (zone['x1'] <= center_x_pct <= zone['x2'] and 
                    zone['y1'] <= center_y_pct <= zone['y2']):
                    
                    violation = {
                        'detection': detection,
                        'zone': zone,
                        'severity': zone.get('sensitivity', 'medium'),
                        'timestamp': time.time()
                    }
                    restricted_zone_violations.append(violation)
                    
                    logging.warning(f"Intruder detected in restricted zone: {zone['name']}")
        
        return restricted_zone_violations
    
    def process_frame(self, frame: np.ndarray) -> Dict:
        """Process a frame and return detection results"""
        if frame is None:
            return {'detections': [], 'violations': [], 'alerts': []}
        
        # Detect objects
        detections = self.detect_objects(frame)
        
        # Check restricted zones
        violations = self.check_restricted_zones(detections, frame.shape)
        
        # Generate alerts
        alerts = self._generate_alerts(detections, violations)
        
        # Update detection count
        if detections:
            self.detection_count += len(detections)
        
        return {
            'detections': detections,
            'violations': violations,
            'alerts': alerts,
            'fps': self.fps,
            'detection_count': self.detection_count
        }
    
    def _generate_alerts(self, detections: List[Dict], violations: List[Dict]) -> List[Dict]:
        """Generate alerts based on detections and violations"""
        alerts = []
        current_time = time.time()
        
        # Check if enough time has passed since last alert
        if current_time - self.last_detection_time < self.detection_cooldown:
            return alerts
        
        # Alert for new detections
        if detections:
            self.consecutive_detections += 1
            
            # Only alert after consecutive detections to reduce false positives
            if self.consecutive_detections >= self.min_consecutive_detections:
                alert = {
                    'type': 'intrusion',
                    'message': f'Intruder detected: {len(detections)} person(s)',
                    'severity': 'high' if violations else 'medium',
                    'detections': detections,
                    'timestamp': current_time
                }
                alerts.append(alert)
                
                self.last_detection_time = current_time
                self.consecutive_detections = 0
        else:
            # Reset consecutive detections if no detections
            self.consecutive_detections = 0
        
        # Alert for restricted zone violations
        for violation in violations:
            alert = {
                'type': 'restricted_zone',
                'message': f'Intruder in restricted zone: {violation["zone"]["name"]}',
                'severity': 'critical',
                'violation': violation,
                'timestamp': current_time
            }
            alerts.append(alert)
        
        return alerts
    
    def draw_detections(self, frame: np.ndarray, detections: List[Dict], 
                       violations: List[Dict] = None) -> np.ndarray:
        """Draw detection boxes and information on frame"""
        frame_copy = frame.copy()
        
        # Draw detection boxes
        for detection in detections:
            x1, y1, x2, y2 = detection['bbox']
            confidence = detection['confidence']
            class_name = detection['class_name']
            
            # Choose color based on confidence
            if confidence > 0.8:
                color = (0, 255, 0)  # Green for high confidence
            elif confidence > 0.6:
                color = (0, 255, 255)  # Yellow for medium confidence
            else:
                color = (0, 0, 255)  # Red for low confidence
            
            # Draw bounding box
            cv2.rectangle(frame_copy, (x1, y1), (x2, y2), color, 2)
            
            # Draw label
            label = f'{class_name}: {confidence:.2f}'
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
            cv2.rectangle(frame_copy, (x1, y1 - label_size[1] - 10), 
                         (x1 + label_size[0], y1), color, -1)
            cv2.putText(frame_copy, label, (x1, y1 - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        
        # Draw restricted zone violations
        if violations:
            for violation in violations:
                detection = violation['detection']
                x1, y1, x2, y2 = detection['bbox']
                
                # Draw red box for violations
                cv2.rectangle(frame_copy, (x1, y1), (x2, y2), (0, 0, 255), 3)
                
                # Draw violation label
                label = f'VIOLATION: {violation["zone"]["name"]}'
                cv2.putText(frame_copy, label, (x1, y1 - 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Draw FPS and detection count
        cv2.putText(frame_copy, f'FPS: {self.fps:.1f}', (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame_copy, f'Detections: {self.detection_count}', (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return frame_copy
    
    def get_detection_stats(self) -> Dict:
        """Get detection statistics"""
        stats = {
            'fps': self.fps,
            'detection_count': self.detection_count,
            'avg_processing_time': np.mean(self.processing_times) if self.processing_times else 0,
            'model_loaded': self.is_loaded,
            'confidence_threshold': self.confidence_threshold,
            'last_detection_time': self.last_detection_time
        }
        return stats
    
    def update_confidence_threshold(self, new_threshold: float):
        """Update confidence threshold"""
        if 0.0 <= new_threshold <= 1.0:
            self.confidence_threshold = new_threshold
            logging.info(f"Confidence threshold updated to: {new_threshold}")
        else:
            logging.warning(f"Invalid confidence threshold: {new_threshold}")
    
    def reset_stats(self):
        """Reset detection statistics"""
        self.detection_count = 0
        self.processing_times = []
        self.fps = 0
        logging.info("Detection statistics reset")
    
    def is_model_ready(self) -> bool:
        """Check if model is ready for detection"""
        return self.is_loaded and self.model is not None
