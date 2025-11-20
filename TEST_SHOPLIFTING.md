# Testing Shoplifting Detection

## Prerequisites

1. **Model File**: The shoplifting detection requires a pre-trained model file:
   - Download from: https://github.com/1amitos1/Shoplifting-Detection
   - Place the model file at: `data/models/shoplifting_model.h5`
   - If the model file has a different name, rename it to `shoplifting_model.h5`

2. **Dependencies**: Ensure TensorFlow is installed:
   ```bash
   pip install tensorflow
   ```

## Testing Steps

### Method 1: Using the Web Interface (Recommended)

1. **Start the server**:
   ```bash
   python server.py
   ```

2. **Open the web interface**:
   - Navigate to `http://localhost:5000` in your browser

3. **Enable shoplifting detection**:
   - Look for the "🛒 Shoplifting Detection" toggle button in the web interface
   - Click the button to turn it ON (it should turn green)
   - Check the status indicator - it should show "[OK] Active" if the model is loaded

4. **Test the detection**:
   - Stand in front of the camera
   - Wait for the system to detect and track you (you'll see a bounding box)
   - Wait for face recognition to assign you a Person ID (this may take a few seconds)
   - Once you have a Person ID, the shoplifting detection will start analyzing your behavior
   - **Note**: The model needs 64 frames (~2 seconds at 30fps) before it can make predictions

5. **Observe alerts**:
   - If shoplifting behavior is detected, you'll see:
     - A red alert banner in the top-right corner of the web interface
     - A red bounding box around the person with "SHOPLIFTING!" text
     - Console output showing detection details

### Method 2: Using a Test Script

Run the provided test script:
```bash
python test_shoplifting.py
```

This script will:
- Check if the model file exists
- Test model loading
- Simulate detection with test frames
- Show detection results

### Method 3: Manual Testing with Video File

If you have a video file with shoplifting behavior:

1. Modify `server.py` to use a video file instead of camera:
   ```python
   # In run_camera_loop(), replace:
   self.cap = cv2.VideoCapture(camera_index)
   # With:
   self.cap = cv2.VideoCapture('path/to/your/video.mp4')
   ```

2. Run the server and enable shoplifting detection via web interface

## Troubleshooting

### Model Not Loading

**Problem**: Status shows "Model not loaded" or "[!] Model not loaded"

**Solutions**:
1. Check if the model file exists at `data/models/shoplifting_model.h5`
2. Verify the model file is not corrupted (try re-downloading)
3. Check console output for specific error messages
4. Ensure TensorFlow is installed: `pip install tensorflow`

### Detection Not Working

**Problem**: Model is loaded but no detections occur

**Possible causes**:
1. **Not enough frames**: The model needs 64 frames before making predictions. Wait ~2-3 seconds after enabling.
2. **Person not identified**: Shoplifting detection only works on tracked persons with Person IDs (not temporary "Track-X" IDs). Wait for face recognition to assign an ID.
3. **Confidence threshold**: The default threshold is 0.7. You may need to adjust it in `config.py`:
   ```python
   SHOPLIFTING_CONFIDENCE_THRESHOLD = 0.5  # Lower threshold for more detections
   ```

### Performance Issues

**Problem**: System is slow when shoplifting detection is enabled

**Solutions**:
1. Increase the detection interval in `config.py`:
   ```python
   SHOPLIFTING_DETECTION_INTERVAL = 20  # Process every 20 frames instead of 10
   ```
2. Use GPU acceleration (if available):
   - Install TensorFlow with GPU support
   - Ensure CUDA is properly configured

## Understanding the Detection

- **Model Architecture**: Gate Flow SlowFast 3D CNN
- **Input Requirements**: 
  - Fast channel: 64 frames (RGB + Optical Flow)
  - Slow channel: 4 frames (RGB)
- **Output**: 3-class classification (Normal, Suspicious, Shoplifting)
- **Detection Interval**: Processes every N frames (default: 10) for performance

## Testing Different Behaviors

To test shoplifting detection, you can simulate behaviors that the model might recognize:

1. **Quick hand movements** near items
2. **Reaching into pockets/bags** while near products
3. **Looking around suspiciously** while handling items
4. **Quick movements** away from product areas

**Note**: The actual behaviors the model detects depend on what it was trained on. The model from the repository was trained on specific shoplifting behaviors.

## Console Output

When shoplifting is detected, you'll see output like:
```
⚠️ SHOPLIFTING DETECTED! Person 1 - Confidence: 0.85
```

Check the console for:
- Model loading status
- Detection errors
- Performance metrics



