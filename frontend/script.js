/**
 * Video Surveillance System Dashboard JavaScript
 */

class SurveillanceDashboard {
    constructor() {
        this.socket = null;
        this.isConnected = false;
        this.systemStatus = {};
        this.updateInterval = null;
        this.alertSound = null;
        
        this.initialize();
    }
    
    initialize() {
        this.setupEventListeners();
        this.initializeWebSocket();
        this.startStatusUpdates();
        this.loadInitialData();
        
        // Hide loading overlay after initialization
        setTimeout(() => {
            document.getElementById('loadingOverlay').classList.add('hidden');
        }, 2000);
    }
    
    setupEventListeners() {
        // Control buttons
        document.getElementById('startBtn').addEventListener('click', () => this.startSurveillance());
        document.getElementById('stopBtn').addEventListener('click', () => this.stopSurveillance());
        
        // Video controls
        document.getElementById('fullscreenBtn').addEventListener('click', () => this.toggleFullscreen());
        document.getElementById('snapshotBtn').addEventListener('click', () => this.takeSnapshot());
        
        // Settings
        document.getElementById('openSettingsBtn').addEventListener('click', () => this.openSettings());
        document.getElementById('closeSettingsBtn').addEventListener('click', () => this.closeSettings());
        
        // Refresh buttons
        document.getElementById('refreshAlertsBtn').addEventListener('click', () => this.loadAlerts());
        document.getElementById('refreshEventsBtn').addEventListener('click', () => this.loadEvents());
        
        // Settings controls
        this.setupSettingsControls();
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => this.handleKeyboardShortcuts(e));
    }
    
    setupSettingsControls() {
        // Camera settings
        const brightnessSlider = document.getElementById('brightnessSlider');
        const contrastSlider = document.getElementById('contrastSlider');
        const confidenceSlider = document.getElementById('confidenceSlider');
        const motionThresholdSlider = document.getElementById('motionThresholdSlider');
        
        // Brightness control
        brightnessSlider.addEventListener('input', (e) => {
            document.getElementById('brightnessValue').textContent = e.target.value;
        });
        
        brightnessSlider.addEventListener('change', (e) => {
            this.updateCameraSetting('brightness', e.target.value);
        });
        
        // Contrast control
        contrastSlider.addEventListener('input', (e) => {
            document.getElementById('contrastValue').textContent = e.target.value;
        });
        
        contrastSlider.addEventListener('change', (e) => {
            this.updateCameraSetting('contrast', e.target.value);
        });
        
        // Confidence threshold
        confidenceSlider.addEventListener('input', (e) => {
            document.getElementById('confidenceValue').textContent = e.target.value + '%';
        });
        
        confidenceSlider.addEventListener('change', (e) => {
            this.updateDetectorSetting('confidence_threshold', e.target.value / 100);
        });
        
        // Motion threshold
        motionThresholdSlider.addEventListener('input', (e) => {
            document.getElementById('motionThresholdValue').textContent = e.target.value;
        });
        
        motionThresholdSlider.addEventListener('change', (e) => {
            this.updateMotionSetting('threshold', e.target.value);
        });
        
        // Alert settings
        document.getElementById('emailAlerts').addEventListener('change', (e) => {
            this.updateAlertSetting('enable_email', e.target.checked);
        });
        
        document.getElementById('soundAlerts').addEventListener('change', (e) => {
            this.updateAlertSetting('enable_sound', e.target.checked);
        });
    }
    
    initializeWebSocket() {
        try {
            this.socket = io();
            
            this.socket.on('connect', () => {
                this.isConnected = true;
                this.updateConnectionStatus('online');
                this.socket.emit('get_status');
                console.log('WebSocket connected');
            });
            
            this.socket.on('disconnect', () => {
                this.isConnected = false;
                this.updateConnectionStatus('offline');
                console.log('WebSocket disconnected');
            });
            
            this.socket.on('status_update', (data) => {
                this.handleStatusUpdate(data);
            });
            
            this.socket.on('frame_processed', (data) => {
                this.updateVideoOverlay(data);
            });
            
            this.socket.on('error', (data) => {
                this.showNotification(data.message, 'error');
            });
            
        } catch (error) {
            console.error('Failed to initialize WebSocket:', error);
            this.updateConnectionStatus('offline');
        }
    }
    
    startStatusUpdates() {
        // Update status every 5 seconds
        this.updateInterval = setInterval(() => {
            this.loadSystemStatus();
        }, 5000);
    }
    
    async loadInitialData() {
        try {
            await Promise.all([
                this.loadSystemStatus(),
                this.loadAlerts(),
                this.loadEvents(),
                this.loadStatistics()
            ]);
        } catch (error) {
            console.error('Failed to load initial data:', error);
        }
    }
    
    async loadSystemStatus() {
        try {
            const response = await fetch('/api/status');
            if (response.ok) {
                const status = await response.json();
                this.systemStatus = status;
                this.updateDashboard(status);
            }
        } catch (error) {
            console.error('Failed to load system status:', error);
        }
    }
    
    async loadAlerts() {
        try {
            const response = await fetch('/api/alerts?limit=10');
            if (response.ok) {
                const data = await response.json();
                this.updateAlertsList(data.alerts);
            }
        } catch (error) {
            console.error('Failed to load alerts:', error);
        }
    }
    
    async loadEvents() {
        try {
            const response = await fetch('/api/events?limit=10');
            if (response.ok) {
                const data = await response.json();
                this.updateEventsList(data.events);
            }
        } catch (error) {
            console.error('Failed to load events:', error);
        }
    }
    
    async loadStatistics() {
        try {
            const response = await fetch('/api/status');
            if (response.ok) {
                const status = await response.json();
                this.updateStatistics(status.database);
            }
        } catch (error) {
            console.error('Failed to load statistics:', error);
        }
    }
    
    updateDashboard(status) {
        // Update system status
        this.updateSystemStatus(status);
        
        // Update camera status
        this.updateCameraStatus(status.camera);
        
        // Update detector status
        this.updateDetectorStatus(status.detector);
        
        // Update motion status
        this.updateMotionStatus(status.motion);
        
        // Update database status
        this.updateDatabaseStatus(status.database);
        
        // Update control buttons
        this.updateControlButtons(status.system);
    }
    
    updateSystemStatus(status) {
        const system = status.system;
        
        if (system.is_running) {
            document.getElementById('statusText').textContent = 'Running';
            document.getElementById('statusDot').className = 'status-dot online';
        } else {
            document.getElementById('statusText').textContent = 'Stopped';
            document.getElementById('statusDot').className = 'status-dot offline';
        }
    }
    
    updateCameraStatus(camera) {
        const statusElement = document.getElementById('cameraStatus');
        if (camera.is_connected) {
            statusElement.textContent = 'Online';
            statusElement.className = 'status-value online';
        } else {
            statusElement.textContent = 'Offline';
            statusElement.className = 'status-value offline';
        }
    }
    
    updateDetectorStatus(detector) {
        const statusElement = document.getElementById('modelStatus');
        if (detector.model_loaded) {
            statusElement.textContent = 'Ready';
            statusElement.className = 'status-value online';
        } else {
            statusElement.textContent = 'Not Ready';
            statusElement.className = 'status-value warning';
        }
    }
    
    updateMotionStatus(motion) {
        const statusElement = document.getElementById('motionStatus');
        statusElement.textContent = 'Active';
        statusElement.className = 'status-value online';
    }
    
    updateDatabaseStatus(database) {
        const statusElement = document.getElementById('dbStatus');
        statusElement.textContent = 'Connected';
        statusElement.className = 'status-value online';
    }
    
    updateControlButtons(system) {
        const startBtn = document.getElementById('startBtn');
        const stopBtn = document.getElementById('stopBtn');
        
        if (system.is_running) {
            startBtn.disabled = true;
            stopBtn.disabled = false;
        } else {
            startBtn.disabled = false;
            stopBtn.disabled = true;
        }
    }
    
    updateStatistics(stats) {
        document.getElementById('totalEvents').textContent = stats.total_events || 0;
        document.getElementById('eventsToday').textContent = stats.events_today || 0;
        document.getElementById('totalSnapshots').textContent = stats.total_snapshots || 0;
        document.getElementById('activeAlerts').textContent = stats.unacknowledged_alerts || 0;
    }
    
    updateVideoOverlay(data) {
        document.getElementById('fpsDisplay').textContent = data.fps.toFixed(1);
        document.getElementById('motionDisplay').textContent = data.motion_detected ? 'Yes' : 'None';
        document.getElementById('detectionDisplay').textContent = data.detections;
    }
    
    updateAlertsList(alerts) {
        const alertsList = document.getElementById('alertsList');
        
        if (alerts.length === 0) {
            alertsList.innerHTML = '<div class="no-data">No alerts yet</div>';
            return;
        }
        
        alertsList.innerHTML = alerts.map(alert => `
            <div class="alert-item ${alert.severity}">
                <div class="alert-header">
                    <span class="alert-type">${alert.alert_type}</span>
                    <span class="alert-time">${this.formatTimestamp(alert.timestamp)}</span>
                </div>
                <div class="alert-message">${alert.message}</div>
            </div>
        `).join('');
    }
    
    updateEventsList(events) {
        const eventsList = document.getElementById('eventsList');
        
        if (events.length === 0) {
            eventsList.innerHTML = '<div class="no-data">No events yet</div>';
            return;
        }
        
        eventsList.innerHTML = events.map(event => `
            <div class="event-item">
                <div class="event-header">
                    <span class="event-type">${event.event_type}</span>
                    <span class="event-time">${this.formatTimestamp(event.timestamp)}</span>
                </div>
                <div class="event-description">${event.description || 'No description'}</div>
            </div>
        `).join('');
    }
    
    async startSurveillance() {
        try {
            const response = await fetch('/api/start', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.showNotification('Surveillance started successfully', 'success');
                this.loadSystemStatus();
            } else {
                this.showNotification(data.message, 'error');
            }
        } catch (error) {
            console.error('Failed to start surveillance:', error);
            this.showNotification('Failed to start surveillance', 'error');
        }
    }
    
    async stopSurveillance() {
        try {
            const response = await fetch('/api/stop', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.showNotification('Surveillance stopped successfully', 'success');
                this.loadSystemStatus();
            } else {
                this.showNotification(data.message, 'error');
            }
        } catch (error) {
            console.error('Failed to stop surveillance:', error);
            this.showNotification('Failed to stop surveillance', 'error');
        }
    }
    
    async takeSnapshot() {
        try {
            this.showNotification('Taking snapshot...', 'info');
            
            // For now, just show a notification
            // In a real implementation, this would trigger a snapshot capture
            setTimeout(() => {
                this.showNotification('Snapshot captured successfully', 'success');
            }, 1000);
            
        } catch (error) {
            console.error('Failed to take snapshot:', error);
            this.showNotification('Failed to take snapshot', 'error');
        }
    }
    
    toggleFullscreen() {
        const videoContainer = document.querySelector('.video-container');
        
        if (!document.fullscreenElement) {
            videoContainer.requestFullscreen().catch(err => {
                console.error('Error attempting to enable fullscreen:', err);
            });
        } else {
            document.exitFullscreen();
        }
    }
    
    openSettings() {
        document.getElementById('settingsPanel').classList.add('open');
    }
    
    closeSettings() {
        document.getElementById('settingsPanel').classList.remove('open');
    }
    
    async updateCameraSetting(setting, value) {
        try {
            const response = await fetch('/api/camera/settings', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ [setting]: value })
            });
            
            if (response.ok) {
                this.showNotification('Camera setting updated', 'success');
            }
        } catch (error) {
            console.error('Failed to update camera setting:', error);
        }
    }
    
    async updateDetectorSetting(setting, value) {
        try {
            const response = await fetch('/api/detector/settings', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ [setting]: value })
            });
            
            if (response.ok) {
                this.showNotification('Detector setting updated', 'success');
            }
        } catch (error) {
            console.error('Failed to update detector setting:', error);
        }
    }
    
    async updateMotionSetting(setting, value) {
        try {
            const response = await fetch('/api/motion/settings', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ [setting]: value })
            });
            
            if (response.ok) {
                this.showNotification('Motion detection setting updated', 'success');
            }
        } catch (error) {
            console.error('Failed to update motion setting:', error);
        }
    }
    
    async updateAlertSetting(setting, value) {
        try {
            const response = await fetch('/api/alerts/settings', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ [setting]: value })
            });
            
            if (response.ok) {
                this.showNotification('Alert setting updated', 'success');
            }
        } catch (error) {
            console.error('Failed to update alert setting:', error);
        }
    }
    
    updateConnectionStatus(status) {
        const statusDot = document.getElementById('statusDot');
        const statusText = document.getElementById('statusText');
        
        statusDot.className = `status-dot ${status}`;
        
        switch (status) {
            case 'online':
                statusText.textContent = 'Connected';
                break;
            case 'offline':
                statusText.textContent = 'Disconnected';
                break;
            case 'warning':
                statusText.textContent = 'Warning';
                break;
        }
    }
    
    handleStatusUpdate(data) {
        // Handle real-time status updates from WebSocket
        this.updateVideoOverlay(data);
    }
    
    handleKeyboardShortcuts(e) {
        switch (e.key) {
            case ' ':
                e.preventDefault();
                if (this.systemStatus.system?.is_running) {
                    this.stopSurveillance();
                } else {
                    this.startSurveillance();
                }
                break;
            case 's':
                if (e.ctrlKey) {
                    e.preventDefault();
                    this.takeSnapshot();
                }
                break;
            case 'Escape':
                this.closeSettings();
                break;
        }
    }
    
    showNotification(message, type = 'info') {
        const notifications = document.getElementById('notifications');
        const notification = document.createElement('div');
        
        notification.className = `notification ${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <span>${message}</span>
                <button class="notification-close" onclick="this.parentElement.parentElement.remove()">×</button>
            </div>
        `;
        
        notifications.appendChild(notification);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 5000);
    }
    
    formatTimestamp(timestamp) {
        if (!timestamp) return 'Unknown';
        
        const date = new Date(timestamp);
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMs / 3600000);
        const diffDays = Math.floor(diffMs / 86400000);
        
        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        if (diffHours < 24) return `${diffHours}h ago`;
        if (diffDays < 7) return `${diffDays}d ago`;
        
        return date.toLocaleDateString();
    }
    
    destroy() {
        if (this.updateInterval) {
            clearInterval(this.updateInterval);
        }
        
        if (this.socket) {
            this.socket.disconnect();
        }
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.dashboard = new SurveillanceDashboard();
});

// Handle page unload
window.addEventListener('beforeunload', () => {
    if (window.dashboard) {
        window.dashboard.destroy();
    }
});

// Add notification close functionality
document.addEventListener('click', (e) => {
    if (e.target.classList.contains('notification-close')) {
        e.target.closest('.notification').remove();
    }
});
