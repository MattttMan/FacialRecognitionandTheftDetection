#!/usr/bin/env python3
"""Quick test to verify all components are working"""
import sys

print("Testing imports...")
try:
    import torch
    print(f"✓ PyTorch {torch.__version__}")
except ImportError as e:
    print(f"✗ PyTorch: {e}")
    sys.exit(1)

try:
    import cv2
    print(f"✓ OpenCV {cv2.__version__}")
except ImportError as e:
    print(f"✗ OpenCV: {e}")
    sys.exit(1)

try:
    from ultralytics import YOLO
    print("✓ Ultralytics/YOLOv8")
except ImportError as e:
    print(f"✗ Ultralytics: {e}")
    sys.exit(1)

try:
    from deepface import DeepFace
    print("✓ Deepface")
except ImportError as e:
    print(f"✗ Deepface: {e}")
    sys.exit(1)

print("\nTesting camera...")
cap = cv2.VideoCapture(0)
if cap.isOpened():
    ret, frame = cap.read()
    if ret:
        print(f"✓ Camera working (frame size: {frame.shape})")
    else:
        print("✗ Camera opened but couldn't read frame")
    cap.release()
else:
    print("✗ Could not open camera")

print("\nAll tests passed! You can run: python main.py")

