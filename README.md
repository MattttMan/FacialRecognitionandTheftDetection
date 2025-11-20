# Person Detection and Tracking System with Facial Recognition

A real-time person detection and tracking system that uses facial recognition to identify and track people in video feeds. The system combines YOLOv8 for person detection, ByteTrack for multi-object tracking, FastReID for appearance-based re-identification, and Deepface for facial recognition.

## Features

- **Real-time Person Detection**: Uses YOLOv8 to detect people in live camera feed
- **Multi-Object Tracking**: ByteTrack tracks people across frames even when temporarily occluded
- **Facial Recognition**: Deepface identifies people and assigns persistent IDs
- **Appearance-Based Re-ID**: FastReID helps maintain tracking when faces are not visible
- **Database-Backed**: SQLite database stores person identities and face embeddings
- **GPU Optimized**: Automatically uses GPU when available, falls back to CPU
- **Live Visualization**: Real-time display with bounding boxes and person IDs

## Requirements

- Python 3.8+
- CUDA-capable GPU (optional, but recommended for better performance)
- Webcam or video source

## Installation

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

Note: For GPU support, make sure you have CUDA installed and PyTorch with CUDA support:
```bash
# Install PyTorch with CUDA (check https://pytorch.org for your CUDA version)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

3. Install ByteTrack (if not automatically installed):
```bash
pip install byte-track
```

4. FastReID installation (optional, for better re-identification):
```bash
# FastReID requires additional setup - see FastReID documentation
# The system will work without it using simplified re-identification
```

## Usage

1. Configure settings in `config.py`:
   - Set `CAMERA_INDEX` to your camera index (default: 0)
   - Adjust `USE_GPU` to enable/disable GPU
   - Modify detection and recognition thresholds as needed

2. Run the system:
```bash
python main.py
```

3. Controls:
   - Press 'q' to quit
   - Press 's' to save current frame

## How It Works

1. **Detection**: YOLOv8 detects all people in each frame
2. **Tracking**: ByteTrack assigns track IDs to detections and maintains them across frames
3. **Face Recognition**: Deepface extracts face embeddings and compares them with the database
4. **Identity Assignment**: 
   - If a face matches an existing person in the database, that person's ID is assigned
   - If no match is found, a new person ID is created and the face is registered
5. **Re-identification**: FastReID (or simplified features) helps maintain identity when face is not visible

## Configuration

Key settings in `config.py`:

- `DETECTION_CONFIDENCE_THRESHOLD`: Minimum confidence for person detection (default: 0.5)
- `FACE_RECOGNITION_CONFIDENCE_THRESHOLD`: Minimum similarity for face matching (default: 0.6)
- `FACE_RECOGNITION_INTERVAL`: Process face recognition every N frames (default: 5, for performance)
- `SIMILARITY_THRESHOLD`: Cosine similarity threshold for face matching (default: 0.6)
- `CAMERA_INDEX`: Camera device index (default: 0)

## Database

The system uses SQLite to store:
- Person identities with unique IDs
- Face embeddings for each person
- Timestamps (created_at, last_seen)

Database file: `data/database.db`

## GPU Optimization

The system automatically detects and uses GPU when available. For vast.ai or other cloud GPU services:

1. Ensure CUDA is installed on the system
2. Install PyTorch with CUDA support
3. The system will automatically use GPU for:
   - YOLOv8 person detection
   - Deepface facial recognition (if supported)
   - FastReID feature extraction (if available)

## Troubleshooting

- **Camera not opening**: Check `CAMERA_INDEX` in config.py
- **Low FPS**: Reduce `FACE_RECOGNITION_INTERVAL` or use GPU
- **Memory issues**: Reduce batch size or use smaller YOLOv8 model (yolov8n.pt)
- **Face recognition not working**: Ensure faces are clearly visible and well-lit

## File Structure

```
person-tracker/
├── main.py              # Main application entry point
├── config.py            # Configuration settings
├── detector.py          # YOLOv8 person detection
├── tracker.py           # ByteTrack + FastReID tracking
├── face_recognition.py  # Deepface integration
├── database.py          # SQLite database operations
├── visualizer.py        # Visualization utilities
├── requirements.txt     # Python dependencies
├── README.md           # This file
└── data/
    ├── database.db     # SQLite database (created automatically)
    └── models/         # Model files (downloaded automatically)
```

## Notes

- The first time you run the system, YOLOv8 and Deepface models will be downloaded automatically
- Face recognition is processed every N frames (configurable) to optimize performance
- The system maintains tracking even when faces are not visible using appearance features
- Person IDs are persistent across sessions (stored in database)

## License

This project is provided as-is for educational and research purposes.

