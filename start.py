#!/usr/bin/env python3
"""
Startup script for Video Surveillance System
"""

import os
import sys
import subprocess

def main():
    print("🚀 Starting Video Surveillance System...")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not os.path.exists('backend/app.py'):
        print("❌ Error: Please run this script from the project root directory")
        print("   Current directory:", os.getcwd())
        sys.exit(1)
    
    # Check if Python dependencies are installed
    try:
        import cv2
        import flask
        import ultralytics
        print("✅ Dependencies check passed")
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("📦 Installing dependencies...")
        try:
            subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], check=True)
            print("✅ Dependencies installed successfully")
        except subprocess.CalledProcessError:
            print("❌ Failed to install dependencies")
            sys.exit(1)
    
    # Change to backend directory and start the system
    os.chdir('backend')
    
    print("🔧 Starting Flask application...")
    print("🌐 Dashboard will be available at: http://localhost:5000")
    print("📹 Video feed will be available at: http://localhost:5000/video_feed")
    print("=" * 50)
    print("💡 Press Ctrl+C to stop the system")
    print("=" * 50)
    
    try:
        # Start the Flask application
        subprocess.run([sys.executable, 'app.py'])
    except KeyboardInterrupt:
        print("\n🛑 System stopped by user")
    except Exception as e:
        print(f"❌ Error starting system: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
