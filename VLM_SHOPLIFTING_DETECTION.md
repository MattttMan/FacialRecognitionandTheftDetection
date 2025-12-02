# VLM API Shoplifting Detection

This document explains the new VLM (Vision Language Model) API integration for shoplifting detection using GLM-V.

## Overview

The system now supports **cloud-based AI shoplifting detection** using the GLM-V Vision Language Model API. This provides:

- ✅ **High accuracy** - Advanced multimodal AI trained on diverse scenarios
- ✅ **No local GPU required** - Processing happens in the cloud
- ✅ **Natural language reasoning** - The model explains why it detected shoplifting
- ✅ **Easy to use** - No model files to download or configure
- ✅ **Automatic by default** - VLM API is the default detection method

## Configuration

### API Settings

The VLM API is configured in `config.py`:

```python
# VLM API Configuration for Shoplifting Detection
SHOPLIFTING_DETECTION_METHOD = "vlm_api"  # Default method
VLM_API_KEY = "d3c0db45186c457f94c2817097f3be4c.gi2993qWtKDV1Npg"
VLM_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
VLM_MODEL_NAME = "glm-4v-flash"  # Fast inference model
VLM_API_TIMEOUT = 10  # Timeout in seconds
VLM_FRAME_ANALYSIS_INTERVAL = 30  # Analyze every 30 frames (~1 sec at 30fps)
```

### Key Parameters

- **`SHOPLIFTING_DETECTION_METHOD`**: Set to `"vlm_api"` (default) or `"local_model"`
- **`VLM_API_KEY`**: Your GLM-V API key
- **`VLM_FRAME_ANALYSIS_INTERVAL`**: How often to analyze frames (higher = less API calls)
- **`SHOPLIFTING_CONFIDENCE_THRESHOLD`**: Detection confidence threshold (0.5 default)

## How It Works

### 1. Frame Capture
The system captures frames from the video feed and tracks individual people using bounding boxes.

### 2. Frame Analysis
Every N frames (configured by `VLM_FRAME_ANALYSIS_INTERVAL`), the system:
1. Extracts the person's region of interest (ROI)
2. Encodes the frame as base64 JPEG
3. Sends it to the GLM-V API with a detailed prompt

### 3. AI Analysis
The GLM-V model analyzes the frame looking for:
- Items being concealed in pockets, bags, or clothing
- Furtive glances or checking for cameras/staff
- Nervous body language while handling merchandise
- Attempts to hide items or remove tags
- Quick movements to conceal objects
- Suspicious loitering behavior

### 4. Detection Response
The API returns a structured response:
```
DETECTED: YES/NO
CONFIDENCE: 0-100
REASON: Brief explanation
```

### 5. Alert Generation
If shoplifting is detected with confidence above threshold:
- Visual alert appears on screen
- Audio notification (if enabled)
- Incident is logged with timestamp
- Recording is automatically saved

## Using the System

### Web Interface

1. **Start the Server**
   ```bash
   python server.py
   ```

2. **Enable Detection**
   - Toggle the "Shoplifting" switch to ON in the top bar
   - The system automatically uses VLM API by default

3. **Access Settings**
   - Click the ⚙️ icon next to the Shoplifting toggle
   - Adjust confidence threshold (lower = more sensitive)
   - Switch between detection models if needed

### Switching Detection Methods

You can switch between different detection methods:

1. **VLM API Detection (GLM-V)** 🌐 - Cloud-based AI (default)
2. **YOLOv8 Local** 🔍 - Real-time local object detection
3. **SlowFast 3D CNN** ⚡ - Temporal pattern analysis
4. **Pose-Based** 🧍 - Body pose analysis
5. **Motion-Based** 🏃 - Movement pattern analysis

To switch:
- Open settings (⚙️ icon)
- Select model from "Detection Model" dropdown
- The system will automatically switch

## API Rate Limiting

The VLM detector implements automatic rate limiting:

- **Minimum interval between API calls**: 1 second
- **Frame sampling**: Only analyzes every Nth frame (configurable)
- **Per-person tracking**: Each person has their own analysis schedule

This ensures:
- Reasonable API usage costs
- Reduced latency
- No overwhelming of the API endpoint

## Benefits of VLM API

### vs. Local Models

| Feature | VLM API | Local Models |
|---------|---------|--------------|
| Setup | ✅ Instant | ❌ Complex |
| GPU Required | ✅ No | ⚠️ Recommended |
| Accuracy | ✅ Very High | ⚠️ Varies |
| Reasoning | ✅ Explains decisions | ❌ No explanation |
| Updates | ✅ Automatic | ❌ Manual |
| Internet | ⚠️ Required | ✅ Not needed |
| Cost | ⚠️ API calls | ✅ Free |

### When to Use VLM API

**Use VLM API when:**
- You have reliable internet connection
- You want highest accuracy without local GPU
- You need explainable AI decisions
- You want zero setup complexity

**Use Local Models when:**
- Internet is unreliable or unavailable
- You have a powerful GPU
- You want to minimize API costs
- Privacy is a critical concern

## Cost Estimation

GLM-V API pricing (approximate):
- **glm-4v-flash**: ~$0.001 per request
- **Typical usage**: 30-60 requests/minute with default settings
- **Estimated cost**: $1-3 per hour of continuous monitoring

To reduce costs:
- Increase `VLM_FRAME_ANALYSIS_INTERVAL` (analyze less frequently)
- Only enable detection when needed
- Use local models during low-risk periods

## Troubleshooting

### "API timeout" errors
- Check internet connection
- Increase `VLM_API_TIMEOUT` in config.py
- Reduce frame size (already optimized to 1024px)

### "Rate limited" messages
- This is normal - the system is preventing API spam
- Adjust `VLM_FRAME_ANALYSIS_INTERVAL` if needed
- Consider using local model for high-frequency detection

### Low detection rate
- Lower `SHOPLIFTING_CONFIDENCE_THRESHOLD`
- Ensure good lighting and camera angle
- Check that API key is valid

### High false positive rate
- Increase `SHOPLIFTING_CONFIDENCE_THRESHOLD`
- Ensure camera has clear view
- Consider training local model on your specific environment

## API Key Management

### Getting an API Key

1. Visit: https://open.bigmodel.cn/
2. Register for an account
3. Navigate to API Keys section
4. Create a new API key
5. Copy key to `config.py`

### Security Best Practices

- ⚠️ **Never commit API keys to version control**
- Use environment variables for production:
  ```bash
  export VLM_API_KEY="your-key-here"
  ```
- Rotate keys periodically
- Monitor API usage dashboard
- Set up usage alerts

## Advanced Configuration

### Custom Prompts

You can modify the detection prompt in `vlm_shoplifting_detector.py`:

```python
prompt = """Analyze this surveillance footage frame for potential shoplifting behavior.

Look for these suspicious indicators:
- [Your custom indicators here]
...
"""
```

### Frame Preprocessing

The system automatically:
- Resizes frames to max 1024px (reduces payload)
- Compresses to JPEG at 85% quality
- Adds padding around person bounding box
- Encodes to base64 for API transmission

### Multi-Camera Setup

For multiple cameras:
- Each camera instance runs independently
- API calls are rate-limited per person, not per camera
- Consider load balancing or dedicated API keys per camera

## Integration with Other Systems

### Webhook Notifications

Add webhook support in `server.py`:

```python
def send_webhook(incident_data):
    webhook_url = "https://your-webhook.com/alerts"
    requests.post(webhook_url, json=incident_data)
```

### Database Logging

All incidents are logged to `data/database.db` including:
- Person ID
- Timestamp
- Confidence score
- Video clip path
- AI reasoning (for VLM detections)

## Performance Optimization

### Recommended Settings

**High Accuracy (Higher API Cost)**:
```python
VLM_FRAME_ANALYSIS_INTERVAL = 15  # Analyze every 15 frames
SHOPLIFTING_CONFIDENCE_THRESHOLD = 0.4  # Lower threshold
```

**Balanced (Recommended)**:
```python
VLM_FRAME_ANALYSIS_INTERVAL = 30  # Every 30 frames
SHOPLIFTING_CONFIDENCE_THRESHOLD = 0.5  # Medium threshold
```

**Cost Optimized (Lower API Usage)**:
```python
VLM_FRAME_ANALYSIS_INTERVAL = 60  # Every 60 frames
SHOPLIFTING_CONFIDENCE_THRESHOLD = 0.6  # Higher threshold
```

## References

- **GLM-V GitHub**: https://github.com/zai-org/GLM-V
- **GLM-V Paper**: GLM-4.5V and GLM-4.1V-Thinking: Towards Versatile Multimodal Reasoning
- **API Documentation**: https://open.bigmodel.cn/dev/api

## Support

For issues or questions:
1. Check logs in `server.log`
2. Enable debug mode in `vlm_shoplifting_detector.py`
3. Review API dashboard for rate limits or errors
4. Consider fallback to local models if API unavailable

