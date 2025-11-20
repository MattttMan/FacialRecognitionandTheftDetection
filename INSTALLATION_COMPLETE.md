# Installation Complete! ✅

## Software Successfully Installed

All dependencies have been installed and the software is ready to run.

### Installation Summary

- ✅ Virtual environment created
- ✅ PyTorch 2.9.1 (CPU version)
- ✅ OpenCV 4.12.0
- ✅ Ultralytics/YOLOv8
- ✅ Deepface with TensorFlow
- ✅ All required dependencies

### How to Run

**Option 1: Using the run script**
```bash
cd /Users/matthewwulff/person-tracker
./run.sh
```

**Option 2: Manual activation**
```bash
cd /Users/matthewwulff/person-tracker
source venv/bin/activate
python main.py
```

### Important Notes

1. **Camera Permissions**: On macOS, you may need to grant camera permissions:
   - System Settings → Privacy & Security → Camera
   - Allow Terminal (or your terminal app) to access the camera

2. **First Run**: The first time you run the software:
   - YOLOv8 model will be downloaded (already done - yolov8n.pt)
   - Deepface models will be downloaded automatically on first use
   - This may take a few minutes

3. **Controls**:
   - Press 'q' to quit
   - Press 's' to save current frame

4. **ByteTrack**: The software works without ByteTrack (uses simplified tracker), but for better tracking performance, you can try installing it later:
   ```bash
   source venv/bin/activate
   pip install git+https://github.com/ifzhang/ByteTrack.git
   ```

### Troubleshooting

- **Camera not working**: Check camera permissions in System Settings
- **Slow performance**: The software is running on CPU. For GPU acceleration, you'll need CUDA-capable GPU and PyTorch with CUDA support
- **Model downloads**: Deepface will download models on first use (stored in ~/.deepface/)

### Project Location

All files are in: `/Users/matthewwulff/person-tracker/`

### Next Steps

1. Grant camera permissions if needed
2. Run the software: `./run.sh`
3. The software will:
   - Detect people in your camera feed
   - Track them across frames
   - Recognize faces and assign IDs
   - Create new IDs for unknown faces
   - Display bounding boxes with IDs

Enjoy your person tracking system! 🎉

