"""
Database operations for Video Surveillance System
"""

import sqlite3
import os
import datetime
import logging
from typing import List, Dict, Optional
import config

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    handlers=[
        logging.FileHandler(os.path.join(config.LOG_PATH, 'database.log')),
        logging.StreamHandler()
    ]
)

import threading

class SurveillanceDatabase:
    """Database manager for surveillance system"""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or config.DATABASE_PATH
        self.connection = None
        self.lock = threading.Lock()
        self.init_database()
    
    def init_database(self):
        """Initialize database and create tables if they don't exist"""
        try:
            # Allow connection usage across threads and improve concurrency
            self.connection = sqlite3.connect(
                self.db_path,
                check_same_thread=False
            )
            self.connection.row_factory = sqlite3.Row
            # Enable WAL mode for better read/write concurrency
            try:
                self.connection.execute('PRAGMA journal_mode=WAL')
            except Exception:
                pass
            
            # Create events table
            self.connection.execute('''
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    event_type TEXT NOT NULL,
                    description TEXT,
                    confidence REAL,
                    location_x REAL,
                    location_y REAL,
                    snapshot_path TEXT,
                    processed BOOLEAN DEFAULT FALSE
                )
            ''')
            
            # Create snapshots table
            self.connection.execute('''
                CREATE TABLE IF NOT EXISTS snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    filename TEXT NOT NULL,
                    filepath TEXT NOT NULL,
                    event_id INTEGER,
                    person_count INTEGER DEFAULT 0,
                    confidence REAL,
                    FOREIGN KEY (event_id) REFERENCES events (id)
                )
            ''')
            
            # Create system_logs table
            self.connection.execute('''
                CREATE TABLE IF NOT EXISTS system_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    level TEXT NOT NULL,
                    message TEXT NOT NULL,
                    module TEXT
                )
            ''')
            
            # Create alerts table
            self.connection.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    alert_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    severity TEXT DEFAULT 'medium',
                    acknowledged BOOLEAN DEFAULT FALSE,
                    event_id INTEGER,
                    FOREIGN KEY (event_id) REFERENCES events (id)
                )
            ''')
            
            self.connection.commit()
            logging.info("Database initialized successfully")
            
        except Exception as e:
            logging.error(f"Failed to initialize database: {e}")
            raise
    
    def log_event(self, event_type: str, description: str = None, 
                  confidence: float = None, location: tuple = None, 
                  snapshot_path: str = None) -> int:
        """Log a new event in the database"""
        try:
            with self.lock:
                cursor = self.connection.cursor()
                
                query = '''
                    INSERT INTO events (event_type, description, confidence, location_x, location_y, snapshot_path)
                    VALUES (?, ?, ?, ?, ?, ?)
                '''
                
                location_x = location[0] if location else None
                location_y = location[1] if location else None
                
                cursor.execute(query, (event_type, description, confidence, location_x, location_y, snapshot_path))
                event_id = cursor.lastrowid
                
                self.connection.commit()
                logging.info(f"Event logged: {event_type} - {description}")
                
                return event_id
                
        except Exception as e:
            logging.error(f"Failed to log event: {e}")
            return None
    
    def save_snapshot(self, filename: str, filepath: str, event_id: int = None,
                      person_count: int = 0, confidence: float = None) -> int:
        """Save snapshot information to database"""
        try:
            with self.lock:
                cursor = self.connection.cursor()
                
                query = '''
                    INSERT INTO snapshots (filename, filepath, event_id, person_count, confidence)
                    VALUES (?, ?, ?, ?, ?)
                '''
                
                cursor.execute(query, (filename, filepath, event_id, person_count, confidence))
                snapshot_id = cursor.lastrowid
                
                self.connection.commit()
                logging.info(f"Snapshot saved: {filename}")
                
                return snapshot_id
                
        except Exception as e:
            logging.error(f"Failed to save snapshot: {e}")
            return None
    
    def log_alert(self, alert_type: str, message: str, severity: str = 'medium',
                  event_id: int = None) -> int:
        """Log an alert in the database"""
        try:
            with self.lock:
                cursor = self.connection.cursor()
                
                query = '''
                    INSERT INTO alerts (alert_type, message, severity, event_id)
                    VALUES (?, ?, ?, ?)
                '''
                
                cursor.execute(query, (alert_type, message, severity, event_id))
                alert_id = cursor.lastrowid
                
                self.connection.commit()
                logging.info(f"Alert logged: {alert_type} - {message}")
                
                return alert_id
                
        except Exception as e:
            logging.error(f"Failed to log alert: {e}")
            return None
    
    def get_events(self, limit: int = 100, event_type: str = None) -> List[Dict]:
        """Retrieve events from database"""
        try:
            with self.lock:
                cursor = self.connection.cursor()
                
                if event_type:
                    query = '''
                        SELECT * FROM events 
                        WHERE event_type = ? 
                        ORDER BY timestamp DESC 
                        LIMIT ?
                    '''
                    cursor.execute(query, (event_type, limit))
                else:
                    query = '''
                        SELECT * FROM events 
                        ORDER BY timestamp DESC 
                        LIMIT ?
                    '''
                    cursor.execute(query, (limit,))
                
                events = [dict(row) for row in cursor.fetchall()]
                return events
                
        except Exception as e:
            logging.error(f"Failed to retrieve events: {e}")
            return []
    
    def get_snapshots(self, limit: int = 50) -> List[Dict]:
        """Retrieve snapshots from database"""
        try:
            with self.lock:
                cursor = self.connection.cursor()
                
                query = '''
                    SELECT * FROM snapshots 
                    ORDER BY timestamp DESC 
                    LIMIT ?
                '''
                
                cursor.execute(query, (limit,))
                snapshots = [dict(row) for row in cursor.fetchall()]
                return snapshots
                
        except Exception as e:
            logging.error(f"Failed to retrieve snapshots: {e}")
            return []
    
    def get_alerts(self, limit: int = 50, acknowledged: bool = None) -> List[Dict]:
        """Retrieve alerts from database"""
        try:
            with self.lock:
                cursor = self.connection.cursor()
                
                if acknowledged is not None:
                    query = '''
                        SELECT * FROM alerts 
                        WHERE acknowledged = ? 
                        ORDER BY timestamp DESC 
                        LIMIT ?
                    '''
                    cursor.execute(query, (acknowledged, limit))
                else:
                    query = '''
                        SELECT * FROM alerts 
                        ORDER BY timestamp DESC 
                        LIMIT ?
                    '''
                    cursor.execute(query, (limit,))
                
                alerts = [dict(row) for row in cursor.fetchall()]
                return alerts
                
        except Exception as e:
            logging.error(f"Failed to retrieve alerts: {e}")
            return []
    
    def acknowledge_alert(self, alert_id: int) -> bool:
        """Mark an alert as acknowledged"""
        try:
            with self.lock:
                cursor = self.connection.cursor()
                
                query = '''
                    UPDATE alerts 
                    SET acknowledged = TRUE 
                    WHERE id = ?
                '''
                
                cursor.execute(query, (alert_id,))
                self.connection.commit()
                
                logging.info(f"Alert {alert_id} acknowledged")
                return True
                
        except Exception as e:
            logging.error(f"Failed to acknowledge alert: {e}")
            return False
    
    def get_statistics(self) -> Dict:
        """Get system statistics"""
        try:
            with self.lock:
                cursor = self.connection.cursor()
                
                # Total events
                cursor.execute("SELECT COUNT(*) FROM events")
                total_events = cursor.fetchone()[0]
                
                # Events today
                cursor.execute("""
                    SELECT COUNT(*) FROM events 
                    WHERE DATE(timestamp) = DATE('now')
                """)
                events_today = cursor.fetchone()[0]
                
                # Total snapshots
                cursor.execute("SELECT COUNT(*) FROM snapshots")
                total_snapshots = cursor.fetchone()[0]
                
                # Unacknowledged alerts
                cursor.execute("SELECT COUNT(*) FROM alerts WHERE acknowledged = FALSE")
                unacknowledged_alerts = cursor.fetchone()[0]
                
                # Recent intrusions (last 24 hours)
                cursor.execute("""
                    SELECT COUNT(*) FROM events 
                    WHERE event_type = 'intrusion' 
                    AND timestamp >= datetime('now', '-1 day')
                """)
                recent_intrusions = cursor.fetchone()[0]
                
                stats = {
                    'total_events': total_events,
                    'events_today': events_today,
                    'total_snapshots': total_snapshots,
                    'unacknowledged_alerts': unacknowledged_alerts,
                    'recent_intrusions': recent_intrusions
                }
                
                return stats
                
        except Exception as e:
            logging.error(f"Failed to get statistics: {e}")
            return {}
    
    def cleanup_old_records(self, days: int = 30):
        """Clean up old records to prevent database bloat"""
        try:
            with self.lock:
                cursor = self.connection.cursor()
                
                # Delete old events
                cursor.execute("""
                    DELETE FROM events 
                    WHERE timestamp < datetime('now', '-{} days')
                """.format(days))
                
                # Delete old snapshots
                cursor.execute("""
                    DELETE FROM snapshots 
                    WHERE timestamp < datetime('now', '-{} days')
                """.format(days))
                
                # Delete old alerts
                cursor.execute("""
                    DELETE FROM alerts 
                    WHERE timestamp < datetime('now', '-{} days')
                """.format(days))
                
                # Delete old system logs
                cursor.execute("""
                    DELETE FROM system_logs 
                    WHERE timestamp < datetime('now', '-{} days')
                """.format(days))
                
                self.connection.commit()
                logging.info(f"Cleaned up records older than {days} days")
                
        except Exception as e:
            logging.error(f"Failed to cleanup old records: {e}")
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            logging.info("Database connection closed")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

# Global database instance
db = SurveillanceDatabase()
