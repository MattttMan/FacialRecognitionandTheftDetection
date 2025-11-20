"""
Configuration settings for Person Detection and Tracking System
"""
import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = DATA_DIR / "models"
DATABASE_PATH = DATA_DIR / "database.db"

# Create directories if they don't exist
DATA_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

# Device configuration
USE_GPU = True  # Set to False to force CPU
# Auto-detect GPU availability
try:
    import torch
    DEVICE = "cuda" if (USE_GPU and torch.cuda.is_available()) else "cpu"
except ImportError:
    DEVICE = "cpu"

# Camera configuration
CAMERA_INDEX = 1  # Use index 1 to skip Continuity Camera (index 0) on macOS
# On macOS: Index 0 = Continuity Camera (iPhone), Index 1 = Built-in Mac camera
# Change to 0 if Continuity Camera is disabled

# Detection configuration
DETECTION_CONFIDENCE_THRESHOLD = 0.5
DETECTION_IOU_THRESHOLD = 0.45
PERSON_CLASS_ID = 0  # COCO class ID for person

# Tracking configuration
TRACK_BUFFER = 30  # Number of frames to keep lost tracks
MATCH_THRESHOLD = 0.8  # Threshold for track matching
FRAME_RATE = 30  # Expected frame rate

# Face recognition configuration
FACE_RECOGNITION_CONFIDENCE_THRESHOLD = 0.5  # Lower threshold for better recognition
FACE_DETECTION_BACKEND = "opencv"  # Options: opencv, ssd, dlib, mtcnn, retinaface
FACE_MODEL = "VGG-Face"  # Options: VGG-Face, Facenet, OpenFace, DeepFace, DeepID, Dlib, ArcFace
FACE_RECOGNITION_INTERVAL = 10  # Process face recognition every 10 frames for stability (tracker maintains continuity between checks)

# Database configuration
EMBEDDING_DIMENSION = 128  # Dimension of face embeddings (varies by model)
SIMILARITY_THRESHOLD = 0.6  # Cosine similarity threshold for face matching

# Visualization configuration
SHOW_CONFIDENCE = True
BOX_COLOR = (0, 255, 0)  # Green for bounding boxes
TEXT_COLOR = (255, 255, 255)  # White for text
TEXT_THICKNESS = 2
BOX_THICKNESS = 2

# Performance optimization
BATCH_SIZE = 1  # For processing multiple frames (can be increased for GPU)
SKIP_FRAMES = 0  # Skip N frames for faster processing (0 = process all frames)

# Shoplifting detection configuration
SHOPLIFTING_DETECTION_ENABLED = False  # Default disabled
SHOPLIFTING_CONFIDENCE_THRESHOLD = 0.5  # Confidence threshold (lowered for better detection of pocket-hiding actions)
SHOPLIFTING_DETECTION_INTERVAL = 1  # Process every N frames (1 = every frame, higher = less frequent)

