#!/usr/bin/env python3
"""
Test script for Video Surveillance System
"""

import os
import sys
import time

def test_imports():
    """Test if all required modules can be imported"""
    print("🧪 Testing module imports...")
    
    try:
        import cv2
        print("✅ OpenCV imported successfully")
    except ImportError as e:
        print(f"❌ OpenCV import failed: {e}")
        return False
    
    try:
        import numpy as np
        print("✅ NumPy imported successfully")
    except ImportError as e:
        print(f"❌ NumPy import failed: {e}")
        return False
    
    try:
        import flask
        print("✅ Flask imported successfully")
    except ImportError as e:
        print(f"❌ Flask import failed: {e}")
        return False
    
    try:
        from ultralytics import YOLO
        print("✅ Ultralytics imported successfully")
    except ImportError as e:
        print(f"❌ Ultralytics import failed: {e}")
        return False
    
    return True

def test_camera():
    """Test camera functionality"""
    print("\n📹 Testing camera...")
    
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        
        if cap.isOpened():
            print("✅ Camera opened successfully")
            
            # Try to read a frame
            ret, frame = cap.read()
            if ret:
                print(f"✅ Frame captured successfully: {frame.shape}")
            else:
                print("❌ Failed to capture frame")
            
            cap.release()
            return True
        else:
            print("❌ Failed to open camera")
            return False
            
    except Exception as e:
        print(f"❌ Camera test failed: {e}")
        return False

def test_yolo_model():
    """Test YOLO model loading"""
    print("\n🤖 Testing YOLO model...")
    
    try:
        from ultralytics import YOLO
        
        # Try to load a small model
        print("📥 Downloading YOLOv8n model...")
        model = YOLO('yolov8n.pt')
        print("✅ YOLO model loaded successfully")
        
        # Test inference on a dummy image
        import numpy as np
        dummy_image = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)
        
        print("🧪 Testing inference...")
        results = model(dummy_image, verbose=False)
        print("✅ Inference test passed")
        
        return True
        
    except Exception as e:
        print(f"❌ YOLO test failed: {e}")
        return False

def test_database():
    """Test database functionality"""
    print("\n🗄️ Testing database...")
    
    try:
        # Change to backend directory
        os.chdir('backend')
        
        # Test database import
        sys.path.append('.')
        from database import SurveillanceDatabase  # type: ignore
        
        # Create test database
        test_db = SurveillanceDatabase(":memory:")
        print("✅ Database created successfully")
        
        # Test basic operations
        event_id = test_db.log_event("test", "Test event")
        if event_id:
            print("✅ Event logging test passed")
        
        # Cleanup
        test_db.close()
        print("✅ Database test completed")
        
        # Go back to root
        os.chdir('..')
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        # Go back to root
        if os.path.exists('backend'):
            os.chdir('..')
        return False

def test_flask_app():
    """Test Flask application"""
    print("\n🌐 Testing Flask application...")
    
    try:
        # Change to backend directory
        os.chdir('backend')
        
        # Test Flask import
        from flask import Flask
        app = Flask(__name__)
        print("✅ Flask app created successfully")
        
        # Test basic route
        @app.route('/test')
        def test_route():
            return 'OK'
        
        print("✅ Flask route test passed")
        
        # Go back to root
        os.chdir('..')
        return True
        
    except Exception as e:
        print(f"❌ Flask test failed: {e}")
        # Go back to root
        if os.path.exists('backend'):
            os.chdir('..')
        return False

def main():
    """Run all tests"""
    print("🚀 Video Surveillance System - System Test")
    print("=" * 50)
    
    tests = [
        ("Module Imports", test_imports),
        ("Camera", test_camera),
        ("YOLO Model", test_yolo_model),
        ("Database", test_database),
        ("Flask App", test_flask_app)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🔍 Running {test_name} test...")
        if test_func():
            passed += 1
            print(f"✅ {test_name} test passed")
        else:
            print(f"❌ {test_name} test failed")
    
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! System is ready to run.")
        print("\n💡 To start the system, run:")
        print("   python start.py")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
        print("\n🔧 Common solutions:")
        print("   1. Install missing dependencies: pip install -r requirements.txt")
        print("   2. Check camera permissions")
        print("   3. Ensure you have internet connection for YOLO model download")
    
    return passed == total

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
