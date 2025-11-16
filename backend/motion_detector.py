"""
Motion Detection Module for Video Surveillance System
"""

import cv2
import numpy as np
import time
import logging
from typing import List, Dict, Tuple, Optional
import config

class MotionDetector:
    """Advanced motion detection system"""
    
    def __init__(self, threshold: int = None, min_area: int = None, history: int = None):
        self.threshold = threshold or config.MOTION_THRESHOLD
        self.min_area = min_area or config.MOTION_MIN_AREA
        self.history = history or config.MOTION_HISTORY
        
        # Background subtraction
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=self.history,
            varThreshold=self.threshold,
            detectShadows=True
        )
        
        # Motion state
        self.motion_detected = False
        self.last_motion_time = 0
        self.motion_cooldown = 2.0  # seconds
        self.motion_count = 0
        
        # Performance metrics
        self.processing_times = []
        self.motion_areas = []
        
        # Frame history for temporal analysis
        self.frame_history = []
        self.max_history = 5
        
        logging.info("Motion detector initialized")
    
    def detect_motion(self, frame: np.ndarray) -> Dict:
        """Detect motion in the frame"""
        if frame is None:
            return {'motion_detected': False, 'motion_areas': [], 'confidence': 0.0}
        
        try:
            start_time = time.time()
            
            # Convert to grayscale for motion detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (21, 21), 0)
            
            # Apply background subtraction
            fg_mask = self.bg_subtractor.apply(blurred)
            
            # Remove shadows (set to 0)
            fg_mask[fg_mask == 127] = 0
            
            # Find contours of motion areas
            contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Filter contours by area
            motion_areas = []
            total_motion_area = 0
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > self.min_area:
                    # Get bounding rectangle
                    x, y, w, h = cv2.boundingRect(contour)
                    motion_areas.append({
                        'bbox': (x, y, x + w, y + h),
                        'area': area,
                        'center': (x + w // 2, y + h // 2)
                    })
                    total_motion_area += area
            
            # Determine if motion is detected
            current_time = time.time()
            motion_detected = len(motion_areas) > 0
            
            # Update motion state
            if motion_detected:
                if not self.motion_detected or (current_time - self.last_motion_time) > self.motion_cooldown:
                    self.motion_count += 1
                    self.last_motion_time = current_time
                
                self.motion_detected = True
            else:
                # Reset motion state after cooldown
                if current_time - self.last_motion_time > self.motion_cooldown:
                    self.motion_detected = False
            
            # Calculate motion confidence based on area and number of regions
            confidence = min(1.0, (total_motion_area / (frame.shape[0] * frame.shape[1])) * 100)
            
            # Calculate processing time
            processing_time = time.time() - start_time
            self.processing_times.append(processing_time)
            
            # Keep only recent processing times
            if len(self.processing_times) > 30:
                self.processing_times.pop(0)
            
            # Update motion areas history
            self.motion_areas.append({
                'timestamp': current_time,
                'areas': motion_areas,
                'total_area': total_motion_area
            })
            
            # Keep only recent motion history
            if len(self.motion_areas) > 50:
                self.motion_areas.pop(0)
            
            return {
                'motion_detected': motion_detected,
                'motion_areas': motion_areas,
                'confidence': confidence,
                'total_area': total_motion_area,
                'motion_count': self.motion_count
            }
            
        except Exception as e:
            logging.error(f"Error during motion detection: {e}")
            return {'motion_detected': False, 'motion_areas': [], 'confidence': 0.0}
    
    def detect_motion_advanced(self, frame: np.ndarray) -> Dict:
        """Advanced motion detection using frame differencing"""
        if frame is None:
            return {'motion_detected': False, 'motion_areas': [], 'confidence': 0.0}
        
        try:
            start_time = time.time()
            
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Add current frame to history
            self.frame_history.append(gray.copy())
            
            # Keep only recent frames
            if len(self.frame_history) > self.max_history:
                self.frame_history.pop(0)
            
            # Need at least 2 frames for comparison
            if len(self.frame_history) < 2:
                return {'motion_detected': False, 'motion_areas': [], 'confidence': 0.0}
            
            # Calculate frame difference
            frame_diff = cv2.absdiff(self.frame_history[-1], self.frame_history[-2])
            
            # Apply threshold
            _, thresh = cv2.threshold(frame_diff, self.threshold, 255, cv2.THRESH_BINARY)
            
            # Apply morphological operations to reduce noise
            kernel = np.ones((5, 5), np.uint8)
            thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
            thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            
            # Find contours
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Filter contours by area
            motion_areas = []
            total_motion_area = 0
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > self.min_area:
                    x, y, w, h = cv2.boundingRect(contour)
                    motion_areas.append({
                        'bbox': (x, y, x + w, y + h),
                        'area': area,
                        'center': (x + w // 2, y + h // 2)
                    })
                    total_motion_area += area
            
            # Determine motion state
            current_time = time.time()
            motion_detected = len(motion_areas) > 0
            
            # Update motion state
            if motion_detected:
                if not self.motion_detected or (current_time - self.last_motion_time) > self.motion_cooldown:
                    self.motion_count += 1
                    self.last_motion_time = current_time
                
                self.motion_detected = True
            else:
                if current_time - self.last_motion_time > self.motion_cooldown:
                    self.motion_detected = False
            
            # Calculate confidence
            confidence = min(1.0, (total_motion_area / (frame.shape[0] * frame.shape[1])) * 100)
            
            return {
                'motion_detected': motion_detected,
                'motion_areas': motion_areas,
                'confidence': confidence,
                'total_area': total_motion_area,
                'motion_count': self.motion_count,
                'method': 'frame_differencing'
            }
            
        except Exception as e:
            logging.error(f"Error during advanced motion detection: {e}")
            return {'motion_detected': False, 'motion_areas': [], 'confidence': 0.0}
    
    def draw_motion_areas(self, frame: np.ndarray, motion_areas: List[Dict]) -> np.ndarray:
        """Draw motion areas on the frame"""
        frame_copy = frame.copy()
        
        for area in motion_areas:
            x1, y1, x2, y2 = area['bbox']
            area_size = area['area']
            
            # Choose color based on area size
            if area_size > 10000:  # Large motion area
                color = (0, 0, 255)  # Red
            elif area_size > 5000:   # Medium motion area
                color = (0, 255, 255)  # Yellow
            else:                     # Small motion area
                color = (0, 255, 0)  # Green
            
            # Draw bounding box
            cv2.rectangle(frame_copy, (x1, y1), (x2, y2), color, 2)
            
            # Draw area label
            label = f'Motion: {area_size}'
            cv2.putText(frame_copy, label, (x1, y1 - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        # Draw motion statistics
        cv2.putText(frame_copy, f'Motion Count: {self.motion_count}', (10, 90), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return frame_copy
    
    def get_motion_stats(self) -> Dict:
        """Get motion detection statistics"""
        stats = {
            'motion_detected': self.motion_detected,
            'motion_count': self.motion_count,
            'last_motion_time': self.last_motion_time,
            'avg_processing_time': np.mean(self.processing_times) if self.processing_times else 0,
            'threshold': self.threshold,
            'min_area': self.min_area
        }
        return stats
    
    def update_threshold(self, new_threshold: int):
        """Update motion detection threshold"""
        if new_threshold > 0:
            self.threshold = new_threshold
            # Recreate background subtractor with new threshold
            self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
                history=self.history,
                varThreshold=self.threshold,
                detectShadows=True
            )
            logging.info(f"Motion threshold updated to: {new_threshold}")
        else:
            logging.warning(f"Invalid motion threshold: {new_threshold}")
    
    def update_min_area(self, new_min_area: int):
        """Update minimum motion area"""
        if new_min_area > 0:
            self.min_area = new_min_area
            logging.info(f"Minimum motion area updated to: {new_min_area}")
        else:
            logging.warning(f"Invalid minimum motion area: {new_min_area}")
    
    def reset_stats(self):
        """Reset motion detection statistics"""
        self.motion_count = 0
        self.motion_detected = False
        self.last_motion_time = 0
        self.processing_times = []
        self.motion_areas = []
        logging.info("Motion detection statistics reset")
    
    def get_motion_history(self, minutes: int = 5) -> List[Dict]:
        """Get motion history for the specified time period"""
        current_time = time.time()
        cutoff_time = current_time - (minutes * 60)
        
        recent_motion = [
            motion for motion in self.motion_areas
            if motion['timestamp'] > cutoff_time
        ]
        
        return recent_motion
    
    def is_motion_active(self) -> bool:
        """Check if motion is currently active"""
        current_time = time.time()
        return (self.motion_detected and 
                (current_time - self.last_motion_time) < self.motion_cooldown)
