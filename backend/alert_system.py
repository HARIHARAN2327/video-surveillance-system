"""
Alert System for Video Surveillance System
"""

import time
import logging
import threading
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Optional
import config
from database import db

class AlertSystem:
    """Comprehensive alert system for surveillance events"""
    
    def __init__(self):
        self.enable_email_alerts = config.ENABLE_EMAIL_ALERTS
        self.enable_sound_alerts = config.ENABLE_SOUND_ALERTS
        self.enable_screen_alerts = config.ENABLE_SCREEN_ALERTS
        
        # Alert state
        self.active_alerts = []
        self.alert_history = []
        self.last_alert_time = 0
        self.alert_cooldown = config.ALERT_COOLDOWN
        
        # Email configuration
        self.smtp_server = config.SMTP_SERVER
        self.smtp_port = config.SMTP_PORT
        self.email_username = config.EMAIL_USERNAME
        self.email_password = config.EMAIL_PASSWORD
        self.recipient_email = config.RECIPIENT_EMAIL
        
        # Sound alerts
        self.sound_thread = None
        self.sound_playing = False
        
        # Alert queue
        self.alert_queue = []
        self.queue_processor = None
        self.is_processing = False
        
        # Start alert queue processor
        self._start_queue_processor()
        
        logging.info("Alert system initialized")
    
    def _start_queue_processor(self):
        """Start the alert queue processor thread"""
        self.is_processing = True
        self.queue_processor = threading.Thread(target=self._process_alert_queue, daemon=True)
        self.queue_processor.start()
        logging.info("Alert queue processor started")
    
    def _process_alert_queue(self):
        """Process alerts from the queue"""
        while self.is_processing:
            if self.alert_queue:
                alert = self.alert_queue.pop(0)
                self._process_single_alert(alert)
            else:
                time.sleep(0.1)  # Small delay when queue is empty
    
    def _process_single_alert(self, alert: Dict):
        """Process a single alert"""
        try:
            current_time = time.time()
            
            # Check cooldown
            if current_time - self.last_alert_time < self.alert_cooldown:
                logging.debug(f"Alert skipped due to cooldown: {alert['message']}")
                return
            
            # Process alert based on type
            if alert['type'] == 'intrusion':
                self._handle_intrusion_alert(alert)
            elif alert['type'] == 'restricted_zone':
                self._handle_restricted_zone_alert(alert)
            elif alert['type'] == 'motion':
                self._handle_motion_alert(alert)
            elif alert['type'] == 'system':
                self._handle_system_alert(alert)
            
            # Update last alert time
            self.last_alert_time = current_time
            
            # Add to history
            self.alert_history.append({
                'timestamp': current_time,
                'alert': alert
            })
            
            # Keep only recent history
            if len(self.alert_history) > 100:
                self.alert_history.pop(0)
            
        except Exception as e:
            logging.error(f"Error processing alert: {e}")
    
    def _handle_intrusion_alert(self, alert: Dict):
        """Handle intrusion alerts"""
        logging.warning(f"INTRUSION ALERT: {alert['message']}")
        
        # Send email alert
        if self.enable_email_alerts:
            self._send_email_alert(alert)
        
        # Play sound alert
        if self.enable_sound_alerts:
            self._play_sound_alert('intrusion')
        
        # Show screen alert
        if self.enable_screen_alerts:
            self._show_screen_alert(alert)
    
    def _handle_restricted_zone_alert(self, alert: Dict):
        """Handle restricted zone violation alerts"""
        logging.critical(f"RESTRICTED ZONE VIOLATION: {alert['message']}")
        
        # Send immediate email alert
        if self.enable_email_alerts:
            self._send_email_alert(alert, priority='high')
        
        # Play urgent sound
        if self.enable_sound_alerts:
            self._play_sound_alert('critical')
        
        # Show urgent screen alert
        if self.enable_screen_alerts:
            self._show_screen_alert(alert, urgent=True)
    
    def _handle_motion_alert(self, alert: Dict):
        """Handle motion detection alerts"""
        logging.info(f"MOTION ALERT: {alert['message']}")
        
        # Send email alert for significant motion
        if self.enable_email_alerts and alert.get('severity') == 'high':
            self._send_email_alert(alert)
        
        # Play motion sound
        if self.enable_sound_alerts:
            self._play_sound_alert('motion')
    
    def _handle_system_alert(self, alert: Dict):
        """Handle system alerts"""
        logging.info(f"SYSTEM ALERT: {alert['message']}")
        
        # Send email for critical system alerts
        if self.enable_email_alerts and alert.get('severity') == 'critical':
            self._send_email_alert(alert)
    
    def _send_email_alert(self, alert: Dict, priority: str = 'normal'):
        """Send email alert"""
        try:
            if not all([self.smtp_server, self.email_username, self.email_password, self.recipient_email]):
                logging.warning("Email configuration incomplete, skipping email alert")
                return
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_username
            msg['To'] = self.recipient_email
            msg['Subject'] = f"SECURITY ALERT: {alert['type'].upper()}"
            
            # Set priority
            if priority == 'high':
                msg['X-Priority'] = '1'
                msg['X-MSMail-Priority'] = 'High'
            
            # Create email body
            body = f"""
            Security Alert Detected!
            
            Type: {alert['type'].upper()}
            Message: {alert['message']}
            Severity: {alert.get('severity', 'medium')}
            Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}
            
            This is an automated alert from your Video Surveillance System.
            Please check the system immediately.
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Add image if available
            if 'snapshot_path' in alert and os.path.exists(alert['snapshot_path']):
                with open(alert['snapshot_path'], 'rb') as f:
                    img = MIMEImage(f.read())
                    img.add_header('Content-ID', '<snapshot>')
                    img.add_header('Content-Disposition', 'inline', filename='intruder_snapshot.jpg')
                    msg.attach(img)
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_username, self.email_password)
                server.send_message(msg)
            
            logging.info(f"Email alert sent successfully to {self.recipient_email}")
            
        except Exception as e:
            logging.error(f"Failed to send email alert: {e}")
    
    def _play_sound_alert(self, alert_type: str):
        """Play sound alert"""
        try:
            if self.sound_playing:
                return  # Don't overlap sounds
            
            self.sound_playing = True
            
            # Start sound in separate thread
            self.sound_thread = threading.Thread(
                target=self._play_sound_file,
                args=(alert_type,),
                daemon=True
            )
            self.sound_thread.start()
            
        except Exception as e:
            logging.error(f"Failed to play sound alert: {e}")
            self.sound_playing = False
    
    def _play_sound_file(self, alert_type: str):
        """Play the actual sound file"""
        try:
            # Define sound files for different alert types
            sound_files = {
                'intrusion': 'alert.wav',
                'critical': 'critical.wav',
                'motion': 'motion.wav'
            }
            
            sound_file = sound_files.get(alert_type, 'alert.wav')
            sound_path = os.path.join('assets', 'sounds', sound_file)
            
            # Try to play sound using different methods
            if os.path.exists(sound_path):
                try:
                    # Use pygame for sound
                    import pygame  # type: ignore
                    pygame.mixer.init()
                    pygame.mixer.music.load(sound_path)
                    pygame.mixer.music.play()
                    while pygame.mixer.music.get_busy():
                        time.sleep(0.1)
                except Exception:
                    # Fallback to system beep
                    print('\a')  # System beep
            else:
                # Fallback to system beep
                print('\a')
            
        except Exception as e:
            logging.error(f"Failed to play sound file: {e}")
        finally:
            self.sound_playing = False
    
    def _show_screen_alert(self, alert: Dict, urgent: bool = False):
        """Show screen alert (console output for now)"""
        try:
            if urgent:
                # Critical alert - multiple lines
                print("\n" + "="*80)
                print("🚨 CRITICAL SECURITY ALERT 🚨")
                print("="*80)
                print(f"Type: {alert['type'].upper()}")
                print(f"Message: {alert['message']}")
                print(f"Severity: {alert.get('severity', 'medium')}")
                print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
                print("="*80 + "\n")
            else:
                # Normal alert
                print(f"🔔 Alert: {alert['message']}")
            
        except Exception as e:
            logging.error(f"Failed to show screen alert: {e}")
    
    def send_alert(self, alert_type: str, message: str, severity: str = 'medium', 
                   data: Dict = None, snapshot_path: str = None):
        """Send an alert through the system"""
        alert = {
            'type': alert_type,
            'message': message,
            'severity': severity,
            'data': data or {},
            'snapshot_path': snapshot_path,
            'timestamp': time.time()
        }
        
        # Add to queue for processing
        self.alert_queue.append(alert)
        
        # Log alert to database
        db.log_alert(
            alert_type=alert_type,
            message=message,
            severity=severity
        )
        
        logging.info(f"Alert queued: {alert_type} - {message}")
    
    def send_intrusion_alert(self, detections: List[Dict], violations: List[Dict] = None):
        """Send intrusion alert with detection details"""
        if not detections:
            return
        
        message = f"Intruder detected: {len(detections)} person(s)"
        severity = 'critical' if violations else 'high'
        
        data = {
            'detections': detections,
            'violations': violations,
            'person_count': len(detections)
        }
        
        self.send_alert('intrusion', message, severity, data)
    
    def send_motion_alert(self, motion_data: Dict):
        """Send motion detection alert"""
        if not motion_data.get('motion_detected'):
            return
        
        message = f"Motion detected: {motion_data.get('motion_count', 0)} areas"
        severity = 'medium'
        
        if motion_data.get('total_area', 0) > 10000:
            severity = 'high'
        
        data = {
            'motion_areas': motion_data.get('motion_areas', []),
            'total_area': motion_data.get('total_area', 0),
            'confidence': motion_data.get('confidence', 0)
        }
        
        self.send_alert('motion', message, severity, data)
    
    def send_system_alert(self, message: str, severity: str = 'info'):
        """Send system alert"""
        self.send_alert('system', message, severity)
    
    def get_active_alerts(self) -> List[Dict]:
        """Get currently active alerts"""
        return self.active_alerts.copy()
    
    def get_alert_history(self, limit: int = 50) -> List[Dict]:
        """Get alert history"""
        return self.alert_history[-limit:] if self.alert_history else []
    
    def clear_alert_history(self):
        """Clear alert history"""
        self.alert_history.clear()
        logging.info("Alert history cleared")
    
    def update_email_config(self, smtp_server: str, smtp_port: int, 
                           username: str, password: str, recipient: str):
        """Update email configuration"""
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.email_username = username
        self.email_password = password
        self.recipient_email = recipient
        
        logging.info("Email configuration updated")
    
    def test_email_config(self) -> bool:
        """Test email configuration"""
        try:
            if not all([self.smtp_server, self.email_username, self.email_password, self.recipient_email]):
                return False
            
            # Try to connect to SMTP server
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_username, self.email_password)
            
            logging.info("Email configuration test successful")
            return True
            
        except Exception as e:
            logging.error(f"Email configuration test failed: {e}")
            return False
    
    def enable_alerts(self, alert_type: str = None, enable: bool = True):
        """Enable or disable specific alert types"""
        if alert_type == 'email' or alert_type is None:
            self.enable_email_alerts = enable
        if alert_type == 'sound' or alert_type is None:
            self.enable_sound_alerts = enable
        if alert_type == 'screen' or alert_type is None:
            self.enable_screen_alerts = enable
        
        status = "enabled" if enable else "disabled"
        logging.info(f"{alert_type or 'All'} alerts {status}")
    
    def get_alert_stats(self) -> Dict:
        """Get alert system statistics"""
        stats = {
            'active_alerts': len(self.active_alerts),
            'total_alerts': len(self.alert_history),
            'email_enabled': self.enable_email_alerts,
            'sound_enabled': self.enable_sound_alerts,
            'screen_enabled': self.enable_screen_alerts,
            'queue_length': len(self.alert_queue),
            'last_alert_time': self.last_alert_time
        }
        return stats
    
    def shutdown(self):
        """Shutdown alert system"""
        self.is_processing = False
        if self.queue_processor:
            self.queue_processor.join(timeout=1)
        
        logging.info("Alert system shutdown complete")

# Global alert system instance
alert_system = AlertSystem()
