#!/usr/bin/env python3
"""
Test script for shoplifting detection
Tests model loading and basic detection functionality
"""
import sys
import os
from pathlib import Path
import numpy as np
import cv2

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from shoplifting_detector import ShopliftingDetector
import config


def test_model_loading():
    """Test if the model can be loaded"""
    print("=" * 60)
    print("Testing Shoplifting Detection Model Loading")
    print("=" * 60)
    
    model_path = config.MODELS_DIR / "shoplifting_model.h5"
    
    print(f"\n1. Checking model file...")
    if not model_path.exists():
        print(f"   ❌ Model file NOT FOUND at: {model_path}")
        print(f"\n   To download the model:")
        print(f"   1. Visit: https://github.com/1amitos1/Shoplifting-Detection")
        print(f"   2. Download the model file")
        print(f"   3. Place it at: {model_path}")
        return False
    else:
        file_size = model_path.stat().st_size / (1024 * 1024)  # MB
        print(f"   ✓ Model file found: {model_path}")
        print(f"   ✓ File size: {file_size:.2f} MB")
    
    print(f"\n2. Checking TensorFlow installation...")
    try:
        import tensorflow as tf
        print(f"   ✓ TensorFlow version: {tf.__version__}")
        print(f"   ✓ GPU available: {tf.config.list_physical_devices('GPU') != []}")
    except ImportError:
        print(f"   ❌ TensorFlow not installed!")
        print(f"   Install with: pip install tensorflow")
        return False
    
    print(f"\n3. Initializing detector...")
    detector = ShopliftingDetector(enabled=True)
    
    print(f"\n4. Checking model status...")
    if detector.model_loaded and detector.model is not None:
        print(f"   ✓ Model loaded successfully!")
        print(f"   ✓ Model architecture: {type(detector.model).__name__}")
        return True
    else:
        print(f"   ❌ Model failed to load")
        print(f"   Check console output above for error details")
        return False


def test_detection():
    """Test detection with synthetic frames"""
    print("\n" + "=" * 60)
    print("Testing Detection Functionality")
    print("=" * 60)
    
    detector = ShopliftingDetector(enabled=True)
    
    if not detector.model_loaded or detector.model is None:
        print("❌ Cannot test detection - model not loaded")
        return False
    
    print("\n1. Creating test frames...")
    # Create synthetic frames (simulating a person)
    test_frames = []
    for i in range(70):  # More than 64 needed
        # Create a frame with a "person" (colored rectangle)
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        # Add some variation to simulate movement
        x = 200 + int(10 * np.sin(i * 0.1))
        y = 150 + int(5 * np.cos(i * 0.1))
        cv2.rectangle(frame, (x, y), (x + 100, y + 200), (0, 255, 0), -1)
        test_frames.append(frame)
    
    print(f"   ✓ Created {len(test_frames)} test frames")
    
    print("\n2. Testing frame buffer...")
    # Add frames to buffer
    for i, frame in enumerate(test_frames[:64]):
        detector.frame_buffer.append(frame)
        detector.slow_frame_buffer.append(frame)
    
    print(f"   ✓ Fast buffer: {len(detector.frame_buffer)} frames")
    print(f"   ✓ Slow buffer: {len(detector.slow_frame_buffer)} frames")
    
    print("\n3. Testing detection...")
    # Create a test bbox
    bbox = (200, 150, 300, 350)
    
    # Test detection
    is_shoplifting, confidence = detector.detect(test_frames[64], bbox)
    
    print(f"   Detection result:")
    print(f"   - Is shoplifting: {is_shoplifting}")
    print(f"   - Confidence: {confidence:.4f}")
    print(f"   - Threshold: {detector.confidence_threshold}")
    
    if confidence > 0:
        print(f"   ✓ Detection pipeline working!")
    else:
        print(f"   ⚠ No detection (this may be normal with synthetic data)")
    
    return True


def test_integration():
    """Test integration with the server"""
    print("\n" + "=" * 60)
    print("Testing Server Integration")
    print("=" * 60)
    
    print("\n1. Checking server.py imports...")
    try:
        from server import TrackingServer
        print("   ✓ Server imports successfully")
    except ImportError as e:
        print(f"   ❌ Import error: {e}")
        return False
    
    print("\n2. Testing detector initialization in server context...")
    try:
        detector = ShopliftingDetector(enabled=config.SHOPLIFTING_DETECTION_ENABLED)
        print(f"   ✓ Detector initialized")
        print(f"   - Enabled: {detector.enabled}")
        print(f"   - Model loaded: {detector.model_loaded}")
        print(f"   - Is functional: {detector.is_enabled()}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("SHOPLIFTING DETECTION TEST SUITE")
    print("=" * 60)
    
    results = []
    
    # Test 1: Model loading
    results.append(("Model Loading", test_model_loading()))
    
    # Test 2: Detection (only if model loaded)
    if results[0][1]:
        results.append(("Detection", test_detection()))
    else:
        print("\n⚠ Skipping detection test - model not loaded")
        results.append(("Detection", False))
    
    # Test 3: Integration
    results.append(("Server Integration", test_integration()))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "✓ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    all_passed = all(result[1] for result in results)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ All tests passed!")
        print("\nYou can now test shoplifting detection by:")
        print("1. Running: python server.py")
        print("2. Opening: http://localhost:5000")
        print("3. Clicking the 'Shoplifting Detection' toggle button")
    else:
        print("❌ Some tests failed")
        print("\nPlease fix the issues above before testing")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()



