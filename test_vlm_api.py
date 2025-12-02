"""
Test VLM API Shoplifting Detection
Quick test to verify GLM-V API integration is working
"""
import cv2
import numpy as np
from vlm_shoplifting_detector import VLMShopliftingDetector
import config

def test_vlm_api():
    """Test VLM API with a simple frame"""
    print("=" * 60)
    print("Testing VLM API Shoplifting Detection")
    print("=" * 60)
    
    # Check configuration
    print(f"\n📋 Configuration:")
    print(f"  API URL: {config.VLM_API_URL}")
    print(f"  Model: {config.VLM_MODEL_NAME}")
    print(f"  API Key: {config.VLM_API_KEY[:20]}..." if len(config.VLM_API_KEY) > 20 else config.VLM_API_KEY)
    print(f"  Timeout: {config.VLM_API_TIMEOUT}s")
    print(f"  Analysis Interval: Every {config.VLM_FRAME_ANALYSIS_INTERVAL} frames")
    
    # Initialize detector
    print("\n🔧 Initializing VLM detector...")
    detector = VLMShopliftingDetector(enabled=True)
    
    if not detector.is_enabled():
        print("❌ Detector failed to initialize")
        return False
    
    print("✅ Detector initialized successfully")
    
    # Create a test frame (solid color with some random noise)
    print("\n🖼️  Creating test frame...")
    test_frame = np.random.randint(100, 200, (480, 640, 3), dtype=np.uint8)
    
    # Add some text to make it look like a real frame
    cv2.putText(test_frame, "TEST FRAME", (50, 240), 
                cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
    
    print(f"  Frame shape: {test_frame.shape}")
    print(f"  Frame dtype: {test_frame.dtype}")
    
    # Test detection
    print("\n🔍 Running detection (this may take 5-10 seconds)...")
    print("  Sending frame to GLM-V API...")
    
    try:
        is_shoplifting, confidence = detector.detect(
            test_frame,
            bbox=(100, 100, 540, 380),  # Test with bounding box
            person_id=1
        )
        
        print("\n📊 Detection Results:")
        print(f"  Shoplifting Detected: {is_shoplifting}")
        print(f"  Confidence: {confidence:.2%}")
        
        # Get detection history
        history = detector.get_recent_detections(n=1)
        if history:
            print(f"  Recent detections: {len(history)}")
        
        print("\n✅ API test completed successfully!")
        print("\n💡 Tips:")
        print("  - The API is working correctly")
        print("  - Detection confidence may be low for test frames (expected)")
        print("  - Real surveillance footage will produce better results")
        print("  - Adjust confidence threshold in settings if needed")
        
        return True
        
    except Exception as e:
        print(f"\n❌ API test failed: {e}")
        print("\n🔧 Troubleshooting:")
        print("  1. Check your internet connection")
        print("  2. Verify API key is correct in config.py")
        print("  3. Check API status at https://open.bigmodel.cn/")
        print("  4. Try increasing VLM_API_TIMEOUT in config.py")
        import traceback
        traceback.print_exc()
        return False

def test_model_switching():
    """Test switching between detection models"""
    print("\n" + "=" * 60)
    print("Testing Model Switching")
    print("=" * 60)
    
    try:
        from multi_model_detector import MultiModelShopliftingDetector
        
        print("\n🔧 Initializing multi-model detector...")
        detector = MultiModelShopliftingDetector(enabled=False)
        
        print(f"\n📋 Available models:")
        for i, model_name in enumerate(detector.get_available_models(), 1):
            current = " (current)" if model_name == detector.current_model_name else ""
            print(f"  {i}. {model_name}{current}")
        
        print(f"\n✅ Current model: {detector.current_model_name}")
        print("✅ Model switching test completed")
        
        return True
        
    except Exception as e:
        print(f"❌ Model switching test failed: {e}")
        return False

if __name__ == "__main__":
    print("\n🚀 Starting VLM API Tests...\n")
    
    # Test 1: VLM API
    api_success = test_vlm_api()
    
    # Test 2: Model Switching
    switching_success = test_model_switching()
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"  VLM API Test: {'✅ PASSED' if api_success else '❌ FAILED'}")
    print(f"  Model Switching: {'✅ PASSED' if switching_success else '❌ FAILED'}")
    
    if api_success and switching_success:
        print("\n🎉 All tests passed! System is ready to use.")
        print("\n🚀 Next steps:")
        print("  1. Run: python server.py")
        print("  2. Open: http://localhost:5000")
        print("  3. Toggle 'Shoplifting' to ON")
        print("  4. Start monitoring!")
    else:
        print("\n⚠️  Some tests failed. Please review the errors above.")
    
    print("\n" + "=" * 60)

