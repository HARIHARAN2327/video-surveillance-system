import cv2
import time

print("Testing camera...")
cap = cv2.VideoCapture(0)

if cap.isOpened():
    print("✅ Camera opened successfully")
    
    # Wait a moment for camera to initialize
    time.sleep(1)
    
    # Try to read a frame
    ret, frame = cap.read()
    if ret:
        print(f"✅ Frame captured successfully: {frame.shape}")
        
        # Save test image
        cv2.imwrite('test_camera.jpg', frame)
        print("✅ Test image saved as 'test_camera.jpg'")
        
        # Show frame briefly
        cv2.imshow('Test Camera', frame)
        print("Press any key to close...")
        cv2.waitKey(3000)  # Wait 3 seconds
        cv2.destroyAllWindows()
        
    else:
        print("❌ Failed to capture frame")
    
    cap.release()
    print("Camera test completed")
    
else:
    print("❌ Camera not accessible")
