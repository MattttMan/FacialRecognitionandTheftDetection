# Facial Recognition and Theft Detection System

A comprehensive real-time person tracking system with facial recognition, shoplifting detection, and web-based management interface. The system uses YOLOv8 for person detection, ByteTrack for multi-object tracking, Deepface for facial recognition, and a multi-model approach for shoplifting detection.

## Features

- **Real-time Person Detection**: YOLOv8-based detection of people in live camera feed
- **Multi-Object Tracking**: ByteTrack tracks people across frames with persistent IDs
- **Facial Recognition**: Deepface identifies people and assigns persistent IDs
- **Shoplifting Detection**: Multi-model system detects suspicious behavior patterns
- **Web Interface**: Full-featured web dashboard for monitoring and management
- **Offender Tracking**: Mark and track known offenders with visual indicators
- **Evidence Management**: Automatic recording and storage of incidents
- **Database-Backed**: SQLite database stores person identities, face embeddings, and events
- **GPU Optimized**: Automatically uses GPU when available, falls back to CPU

## System Requirements

### Minimum Requirements
- **Operating System**: macOS, Linux, or Windows
- **Python**: 3.8 or higher
- **RAM**: 4GB minimum (8GB+ recommended)
- **Storage**: 2GB free space for models and dependencies
- **Camera**: Webcam or video source

### Recommended Requirements
- **GPU**: CUDA-capable GPU (NVIDIA) for better performance
- **RAM**: 16GB+ for optimal performance
- **CPU**: Multi-core processor (4+ cores)

## Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/MattttMan/FacialRecognitionandTheftDetection.git
cd FacialRecognitionandTheftDetection
```

### Step 2: Create Virtual Environment

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Note**: The first installation may take several minutes as it downloads large dependencies.

### Step 4: Install Optional Dependencies (Recommended)

For better tracking performance, install ByteTrack:
```bash
pip install byte-track
```

Or install from source:
```bash
pip install git+https://github.com/ifzhang/ByteTrack.git
```

### Step 5: GPU Support (Optional but Recommended)

If you have an NVIDIA GPU with CUDA support:

1. **Install CUDA Toolkit** (if not already installed)
   - Visit: https://developer.nvidia.com/cuda-downloads
   - Follow instructions for your operating system

2. **Install PyTorch with CUDA**:
   ```bash
   # For CUDA 11.8
   pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
   
   # For CUDA 12.1
   pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
   ```

   Check your CUDA version:
   ```bash
   nvidia-smi
   ```

3. **Verify GPU Detection**:
   ```bash
   python -c "import torch; print(torch.cuda.is_available())"
   ```
   Should output `True` if GPU is detected.

## Configuration

Edit `config.py` to customize settings:

### Camera Configuration
```python
CAMERA_INDEX = 1  # Change to 0 for default camera, or test different indices
```

**macOS Note**: Index 0 is typically Continuity Camera (iPhone), Index 1 is built-in Mac camera.

### Detection Settings
```python
DETECTION_CONFIDENCE_THRESHOLD = 0.5  # Lower = more detections, higher = more accurate
FACE_RECOGNITION_INTERVAL = 10  # Process face recognition every N frames
```

### Shoplifting Detection
```python
SHOPLIFTING_DETECTION_ENABLED = False  # Set to True to enable
SHOPLIFTING_CONFIDENCE_THRESHOLD = 0.5  # Detection sensitivity
```

### Device Selection
```python
USE_GPU = True  # Set to False to force CPU usage
```

## Running the System

### Option 1: Using the Run Script (Recommended)

**On macOS/Linux:**
```bash
chmod +x run_server.sh
./run_server.sh
```

**With custom port:**
```bash
./run_server.sh 8080
```

**On Windows:**
```bash
run_server.bat
```

### Option 2: Manual Start

```bash
# Activate virtual environment first
source venv/bin/activate  # macOS/Linux
# OR
venv\Scripts\activate     # Windows

# Run the server
python server.py 5001 0.0.0.0
```

**Arguments:**
- First argument: Port number (default: 5001)
- Second argument: Host address (0.0.0.0 for all interfaces, 127.0.0.1 for localhost only)

### Step 3: Access the Web Interface

Open your web browser and navigate to:
```
http://localhost:5001
```

Or if running on a different machine:
```
http://YOUR_IP_ADDRESS:5001
```

## Using the Web Interface

### Dashboard
- **Live Feed**: Real-time video feed with person tracking
- **Stats Cards**: System statistics and metrics
- **Events Sidebar**: Real-time notifications and events

### Navigation Tabs

1. **Persons**
   - View all detected persons
   - Edit names and information
   - Mark/unmark as offenders
   - Delete persons

2. **Evidence**
   - View recorded shoplifting incidents
   - Playback video evidence
   - Download evidence files

3. **Recordings**
   - View all recorded video sessions
   - Playback recordings
   - Manage recordings

4. **Events**
   - View all system events
   - Filter by event type
   - See timestamps and details

5. **Settings**
   - Configure system settings
   - Toggle shoplifting detection
   - Adjust detection thresholds
   - Enable/disable new person notifications

### Manual Event Triggering

Use keyboard shortcuts to manually trigger events:
- **S**: Trigger shoplifting event
- **O**: Trigger offender entered event
- **N**: Trigger new person event

Type a number before pressing the key to assign a specific person ID.

## First Run Setup

### 1. Camera Permissions

**macOS:**
- System Settings → Privacy & Security → Camera
- Allow Terminal (or your terminal app) to access the camera

**Linux:**
- Ensure your user is in the `video` group:
  ```bash
  sudo usermod -a -G video $USER
  ```
- Log out and back in for changes to take effect

**Windows:**
- Camera permissions are typically handled automatically
- Check Windows Privacy Settings if issues occur

### 2. Model Downloads

On first run, the system will automatically download:
- **YOLOv8 Model**: `yolov8n.pt` (~6MB) - downloaded automatically
- **Deepface Models**: Downloaded on first use (~500MB total)
  - Stored in `~/.deepface/` directory
  - May take several minutes on first run

### 3. Database Initialization

The SQLite database (`data/database.db`) is created automatically on first run.

## Project Structure

```
FacialRecognitionandTheftDetection/
├── server.py              # Main Flask web server
├── main.py                # Standalone application (alternative to server)
├── config.py              # Configuration settings
├── detector.py            # YOLOv8 person detection
├── tracker.py             # ByteTrack + tracking logic
├── face_recognition.py    # Deepface integration
├── database.py            # SQLite database operations
├── visualizer.py          # Visualization utilities
├── shoplifting_detector.py # Shoplifting detection models
├── multi_model_detector.py # Multi-model detection system
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── run_server.sh         # Server startup script
└── data/
    ├── database.db       # SQLite database (auto-created)
    ├── models/           # Model files
    ├── recordings/       # Recorded video sessions
    ├── evidence/         # Shoplifting evidence videos
    └── uploads/          # Uploaded video files
```

## Troubleshooting

### Camera Not Opening

1. **Check camera index**:
   ```python
   # In config.py, try different indices:
   CAMERA_INDEX = 0  # or 1, 2, 3...
   ```

2. **Verify camera permissions** (see First Run Setup)

3. **Test camera with OpenCV**:
   ```python
   import cv2
   cap = cv2.VideoCapture(0)  # Try 0, 1, 2...
   print(cap.isOpened())
   ```

### Low Performance / Slow FPS

1. **Enable GPU** (if available):
   - Install CUDA and PyTorch with CUDA support
   - Set `USE_GPU = True` in `config.py`

2. **Increase face recognition interval**:
   ```python
   FACE_RECOGNITION_INTERVAL = 20  # Process less frequently
   ```

3. **Reduce detection confidence**:
   ```python
   DETECTION_CONFIDENCE_THRESHOLD = 0.6  # Higher = fewer detections
   ```

4. **Close other applications** to free up system resources

### Memory Issues

1. **Use smaller YOLOv8 model**:
   - The system uses `yolov8n.pt` (nano) by default
   - This is already the smallest model

2. **Reduce batch size**:
   ```python
   BATCH_SIZE = 1  # Already set to minimum
   ```

3. **Increase system RAM** or use a machine with more memory

### Face Recognition Not Working

1. **Check lighting**: Ensure faces are well-lit and clearly visible

2. **Adjust recognition threshold**:
   ```python
   FACE_RECOGNITION_CONFIDENCE_THRESHOLD = 0.4  # Lower = more matches
   SIMILARITY_THRESHOLD = 0.5  # Lower = more lenient matching
   ```

3. **Verify Deepface models downloaded**:
   - Check `~/.deepface/` directory
   - Models download automatically on first use

### Server Not Starting

1. **Check port availability**:
   ```bash
   # macOS/Linux
   lsof -i :5001
   
   # Windows
   netstat -ano | findstr :5001
   ```

2. **Try different port**:
   ```bash
   python server.py 8080 0.0.0.0
   ```

3. **Check for errors**:
   - Look at terminal output for error messages
   - Check that virtual environment is activated
   - Verify all dependencies are installed

### Database Errors

1. **Check file permissions**:
   ```bash
   ls -la data/database.db
   ```

2. **Delete and recreate** (will lose data):
   ```bash
   rm data/database.db
   # Database will be recreated on next run
   ```

### Import Errors

If you see `ModuleNotFoundError`:

1. **Verify virtual environment is activated**:
   ```bash
   which python  # Should show venv path
   ```

2. **Reinstall dependencies**:
   ```bash
   pip install -r requirements.txt --force-reinstall
   ```

## Performance Tips

1. **Use GPU**: Significant performance improvement (5-10x faster)
2. **Close unnecessary applications**: Free up CPU and RAM
3. **Good lighting**: Improves detection and recognition accuracy
4. **Stable camera position**: Reduces tracking errors
5. **Adjust intervals**: Balance between accuracy and performance

## Security Notes

- The web server runs on `0.0.0.0` by default, making it accessible on your local network
- For production use, consider:
  - Using a reverse proxy (nginx, Apache)
  - Implementing authentication
  - Using HTTPS
  - Restricting access with firewall rules

## License

This project is provided as-is for educational and research purposes.

## Support

For issues, questions, or contributions:
- **GitHub Issues**: https://github.com/MattttMan/FacialRecognitionandTheftDetection/issues
- **Repository**: https://github.com/MattttMan/FacialRecognitionandTheftDetection

## Acknowledgments

- **YOLOv8**: Ultralytics (https://github.com/ultralytics/ultralytics)
- **ByteTrack**: ByteTrack team (https://github.com/ifzhang/ByteTrack)
- **Deepface**: Sefik Ilkin Serengil (https://github.com/serengil/deepface)
- **Flask**: Flask development team (https://flask.palletsprojects.com/)
