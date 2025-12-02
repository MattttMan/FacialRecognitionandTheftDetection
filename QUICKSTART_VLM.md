# 🚀 Quick Start - VLM Shoplifting Detection

## ✅ Setup Complete!

The VLM API shoplifting detection has been successfully integrated and configured. Here's everything you need to know to get started.

---

## 🎯 What Was Done

✅ **VLM API Integrated** - Cloud-based AI for shoplifting detection  
✅ **GLM-V Configured** - Using GLM-4V-Flash model  
✅ **API Key Installed** - Your API key is already configured  
✅ **UI Updated** - Model selector added to settings  
✅ **Dependencies Installed** - requests library installed  
✅ **Default Method** - VLM API runs automatically  

---

## 🚀 How to Start

### 1. Test the Integration (Recommended)

```bash
python3 test_vlm_api.py
```

This will verify:
- ✅ API key is valid
- ✅ API connectivity works
- ✅ Frame encoding successful
- ✅ Model switching works

**Expected output:**
```
✅ Detector initialized successfully
✅ API test completed successfully!
✅ All tests passed! System is ready to use.
```

---

### 2. Start the Server

```bash
python3 server.py
```

The server will start on `http://localhost:5000`

---

### 3. Open Web Interface

Navigate to: **http://localhost:5000**

---

### 4. Enable Shoplifting Detection

1. **Find the "Shoplifting" toggle** in the top right of the page
2. **Click it to turn it ON** (it will turn green)
3. **That's it!** VLM API is now running automatically

---

## ⚙️ Settings & Configuration

### Access Settings

Click the **⚙️ icon** next to the Shoplifting toggle to open settings:

#### Detection Model Selector
Choose which AI model to use:
- **🌐 VLM API (GLM-V)** ← Currently selected (DEFAULT)
- 🔍 YOLOv8 Local
- ⚡ SlowFast 3D CNN
- 🧍 Pose-Based
- 🏃 Motion-Based

#### Confidence Threshold
- **Lower (0.1-0.4)**: More sensitive, more detections, may have false positives
- **Medium (0.5)**: Balanced (RECOMMENDED)
- **Higher (0.6-1.0)**: Less sensitive, fewer false positives, may miss some

---

## 🎮 Using the System

### When Detection is ON:

1. **Normal Operation**
   - System monitors video feed continuously
   - Analyzes frames every ~1 second (configurable)
   - Shows green "Shoplifting: ON" indicator

2. **When Shoplifting Detected**
   - 🔴 **Red alert banner appears**
   - 🔊 **Audio notification** (if enabled)
   - 📹 **Video automatically recorded**
   - 📊 **Incident logged to database**
   - 🧠 **AI reasoning shown** (VLM only)

3. **View Events**
   - Click **"Events"** panel on right side
   - Filter by type: All / Shoplifting / New Person / Offender
   - Click event to see details

---

## 📊 Detection Information

### What VLM Detects:
- ✅ Items concealed in pockets or bags
- ✅ Furtive glances at cameras/staff
- ✅ Nervous body language
- ✅ Attempts to hide merchandise
- ✅ Quick concealment movements
- ✅ Removing tags or packaging
- ✅ Suspicious loitering

### Detection Output Example:
```
DETECTED: YES
CONFIDENCE: 78%
REASON: Person appears to be placing an item in their 
        pocket while glancing around nervously
```

---

## 🔧 Configuration (Optional)

### Change Detection Method

**In the UI:**
- Click ⚙️ icon → Select model from dropdown → Automatically switches

**In config.py:**
```python
# Switch to local model instead of VLM API
SHOPLIFTING_DETECTION_METHOD = "local_model"
```

### Adjust API Settings

Edit `config.py`:

```python
# How often to analyze frames (higher = less API calls, lower cost)
VLM_FRAME_ANALYSIS_INTERVAL = 30  # Every 30 frames (~1 sec)

# Detection sensitivity
SHOPLIFTING_CONFIDENCE_THRESHOLD = 0.5  # 0.0 - 1.0

# API timeout (increase if getting timeout errors)
VLM_API_TIMEOUT = 10  # Seconds
```

### Your API Key

Already configured in `config.py`:
```python
VLM_API_KEY = "d3c0db45186c457f94c2817097f3be4c.gi2993qWtKDV1Npg"
```

**Security tip:** Never commit this file to public repositories!

---

## 💰 API Usage & Costs

### Current Configuration:
- **Model**: glm-4v-flash (fast, cost-effective)
- **Analysis Rate**: ~60 frames/minute/person
- **Typical Cost**: ~$1-3 per hour of monitoring

### Reduce Costs:
```python
# In config.py - analyze less frequently
VLM_FRAME_ANALYSIS_INTERVAL = 60  # Every 60 frames (~2 sec)
```

Or switch to free local models temporarily:
- Use YOLOv8 for routine monitoring
- Switch to VLM API when suspicious activity detected

---

## 🐛 Troubleshooting

### "API timeout" Errors
```python
# In config.py
VLM_API_TIMEOUT = 15  # Increase from 10 to 15
```

### Low Detection Rate
- Lower confidence threshold (⚙️ → slider to left)
- Check camera angle and lighting
- Verify API key is active

### High False Positives
- Raise confidence threshold (⚙️ → slider to right)
- Consider training on your specific environment

### Can't Connect to Server
```bash
# Check if port is in use
lsof -ti:5000

# Kill existing process if needed
kill -9 $(lsof -ti:5000)

# Restart server
python3 server.py
```

---

## 📁 Important Files

### Main Files:
- **`server.py`** - Main web server
- **`config.py`** - Configuration settings
- **`vlm_shoplifting_detector.py`** - VLM API detector

### Documentation:
- **`QUICKSTART_VLM.md`** - This file
- **`VLM_SHOPLIFTING_DETECTION.md`** - Detailed guide
- **`VLM_INTEGRATION_SUMMARY.md`** - Technical details

### Testing:
- **`test_vlm_api.py`** - Integration test

### Data:
- **`data/recordings/`** - Auto-recorded video clips
- **`data/database.db`** - Incident logs and history

---

## 🎯 Recommended Workflow

### Initial Testing:
1. Run `python3 test_vlm_api.py` ✅
2. Start server and open web interface ✅
3. Enable detection with test video
4. Trigger manual test event (press 'S' key)
5. Verify alerts work correctly

### Production Use:
1. Start server: `python3 server.py`
2. Open interface: http://localhost:5000
3. Toggle detection ON
4. Monitor events panel for detections
5. Review recordings in `data/recordings/`

---

## 📞 Support

### If You Need Help:

1. **Check Logs**
   ```bash
   tail -f server.log
   ```

2. **Enable Debug Mode**
   - Already enabled by default
   - Shows detailed API calls in console

3. **Test API Connection**
   ```bash
   python3 test_vlm_api.py
   ```

4. **Switch to Local Model**
   - Click ⚙️ → Select "YOLOv8 Local"
   - Fallback if API issues

---

## 🎉 You're All Set!

The VLM API shoplifting detection is **ready to use** and will run **automatically** when you enable detection.

### Quick Command Summary:
```bash
# Test the integration
python3 test_vlm_api.py

# Start the server
python3 server.py

# Open browser to http://localhost:5000
# Toggle "Shoplifting" to ON
# Done!
```

---

## 📚 Learn More

- **Detailed Guide**: See `VLM_SHOPLIFTING_DETECTION.md`
- **Technical Details**: See `VLM_INTEGRATION_SUMMARY.md`
- **GLM-V GitHub**: https://github.com/zai-org/GLM-V
- **API Docs**: https://open.bigmodel.cn/dev/api

---

**Happy Monitoring! 🚀**

*The VLM API is now your default shoplifting detection method.*  
*You can change it anytime in the settings (⚙️).*

