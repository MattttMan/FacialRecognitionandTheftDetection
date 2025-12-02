# 🔍 Debugging QR Code Issues

## Quick Diagnostic Steps

### Step 1: Check Server Configuration

**Open in browser:**
```
http://localhost:5000/api/debug/qr_config
```

**You should see JSON like:**
```json
{
  "server_host": "0.0.0.0",
  "server_port": 5000,
  "detected_local_ip": "10.104.2.212",
  "environment_PUBLIC_SERVER_URL": null,
  "config_PUBLIC_SERVER_URL": null,
  "qr_code_base_url": "http://10.104.2.212:5000",
  "status": "ok",
  "message": "QR codes will use auto-detected IP"
}
```

**What to check:**
- ✅ `detected_local_ip` should be a real IP (not `127.0.0.1`, `0.0.0.0`, or `localhost`)
- ✅ `qr_code_base_url` should use the detected IP
- ✅ `status` should be `"ok"`

**If you see problems:**
- ❌ `detected_local_ip` is `null` or invalid → Network detection failed
- ❌ `qr_code_base_url` contains `localhost` → QR codes won't work from mobile
- ❌ `status` is `"warning"` → Need to fix IP detection

### Step 2: Check Server Console Output

When you start the server, look for:

```
================================================================================
📡 NETWORK INFORMATION
================================================================================
✅ Local IP Address: 10.104.2.212
✅ Server accessible at: http://10.104.2.212:5000
✅ QR codes will work from: Any device on the same network
================================================================================
```

**If you see:**
```
⚠️  WARNING: Could not auto-detect local IP address!
```

**Then:** IP detection failed - see troubleshooting below.

### Step 3: Check QR Code Generation Logs

When you add a person, watch the server console:

**Good output:**
```
✅ [QR Code] Auto-detected IP: 10.104.2.212
✅ [QR Code] Generated with URL: http://10.104.2.212:5000/access/xK9mP3n...
```

**Bad output:**
```
⚠️  [QR Code] WARNING: Could not detect valid IP!
⚠️  [QR Code] Using fallback URL: http://0.0.0.0:5000/access/...
⚠️  [QR Code] This will NOT work from mobile devices!
```

### Step 4: Test IP Detection Manually

**Run this command:**
```bash
python3 network_utils.py
```

**Expected output:**
```
Testing network detection...
Detected IP: 10.104.2.212
🔍 Auto-detected local IP: 10.104.2.212
✅ QR codes will use: http://10.104.2.212:5000
```

**If it fails:**
- Check your network connection
- Make sure you're connected to WiFi
- Try manual override (see below)

### Step 5: Verify QR Code Content

**Method 1: Scan with any QR reader app**
- Use your phone's camera or a QR reader app
- Scan the QR code
- Check the URL it shows
- Should be: `http://10.104.2.212:5000/access/...`
- Should NOT be: `http://localhost:5000/...` or `http://0.0.0.0:5000/...`

**Method 2: Check QR code file**
```bash
# QR codes are saved here:
ls -la data/qr_codes/

# You can decode them with:
# Install: pip install qrcode[pil]
python3 -c "import qrcode; from PIL import Image; print(qrcode.image.pil.PilImage.open('data/qr_codes/qr_1.png'))"
```

## Common Issues & Fixes

### Issue 1: QR Code Still Has `localhost` or `0.0.0.0`

**Cause:** QR code was generated before auto-detection was fixed, or IP detection failed

**Fix:**
1. **Regenerate QR codes:**
   - Go to http://localhost:5000/store
   - Delete the person
   - Add them again
   - New QR code will have correct IP

2. **Check server logs when generating:**
   - Should see: `✅ [QR Code] Auto-detected IP: ...`
   - If you see warnings, IP detection failed

### Issue 2: IP Detection Returns `null` or Invalid

**Symptoms:**
- Debug endpoint shows `detected_local_ip: null`
- Server shows warning about IP detection

**Fixes:**

**Option A: Manual Override**
```bash
# Find your IP manually
ifconfig | grep "inet " | grep -v 127.0.0.1
# Example output: inet 10.104.2.212

# Set it manually
export PUBLIC_SERVER_URL="http://10.104.2.212:5000"

# Restart server
python server.py --host 0.0.0.0 --port 5000
```

**Option B: Check Network Connection**
```bash
# Make sure you're connected
ping 8.8.8.8

# Check network interfaces
ifconfig  # Mac/Linux
ipconfig  # Windows
```

### Issue 3: Server Running on Wrong Port

**Check:**
```bash
# What port is server actually using?
# Check server startup message or debug endpoint
```

**Fix:**
- The auto-detection uses `self.port` from the server
- Make sure server is started with: `python server.py --host 0.0.0.0 --port 5000`
- Or whatever port you're using

### Issue 4: Multiple Network Interfaces

**Problem:** Computer has WiFi + Ethernet + VPN, wrong IP detected

**Fix:**
```bash
# See all IPs
ifconfig | grep "inet "

# Manually set the correct one
export PUBLIC_SERVER_URL="http://CORRECT_IP:5000"
python server.py --host 0.0.0.0 --port 5000
```

## Testing Checklist

- [ ] Server starts without IP detection warnings
- [ ] Debug endpoint shows valid IP: `/api/debug/qr_config`
- [ ] QR code generation logs show: `✅ Auto-detected IP: ...`
- [ ] QR code contains real IP (not localhost/0.0.0.0)
- [ ] Phone can reach server IP (test in browser: `http://YOUR_IP:5000`)
- [ ] Mobile app can scan and connect

## Manual Testing Commands

### Test 1: Check Current Configuration
```bash
curl http://localhost:5000/api/debug/qr_config | python3 -m json.tool
```

### Test 2: Test IP Detection
```bash
python3 network_utils.py
```

### Test 3: Test Server Accessibility
```bash
# From your phone's browser, try:
http://YOUR_IP:5000/api/debug/qr_config

# Should see JSON response
```

### Test 4: Test QR Code Validation
```bash
# Get an access key from database
sqlite3 data/store.db "SELECT access_key FROM authorized_persons LIMIT 1;"

# Test validation endpoint
curl "http://localhost:5000/api/validate_access?access_key=YOUR_KEY"
```

## Still Not Working?

### Enable Verbose Logging

Add to server.py before QR code generation:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Check Server Logs

When generating QR code, watch for:
- IP detection messages
- QR code URL being logged
- Any error messages

### Verify Network Setup

1. **Same WiFi Network:**
   - Phone and computer must be on same WiFi
   - Check WiFi name matches

2. **Firewall:**
   - Port 5000 must be open
   - Python must be allowed through firewall

3. **Router Settings:**
   - Some routers block device-to-device communication
   - Check for "AP Isolation" setting

## Quick Fix Script

```bash
#!/bin/bash
# Quick fix script

echo "🔍 Detecting IP..."
IP=$(python3 -c "from network_utils import get_local_ip; print(get_local_ip())")

if [ -z "$IP" ] || [ "$IP" == "127.0.0.1" ] || [ "$IP" == "0.0.0.0" ]; then
    echo "❌ Could not detect IP automatically"
    echo "Please set manually:"
    echo "export PUBLIC_SERVER_URL=\"http://YOUR_IP:5000\""
    exit 1
fi

echo "✅ Detected IP: $IP"
echo "Setting PUBLIC_SERVER_URL..."
export PUBLIC_SERVER_URL="http://$IP:5000"

echo "🚀 Starting server..."
python server.py --host 0.0.0.0 --port 5000
```

Save as `start_server_auto.sh` and run:
```bash
chmod +x start_server_auto.sh
./start_server_auto.sh
```

## Need More Help?

1. Check `/api/debug/qr_config` endpoint
2. Check server console logs
3. Test IP detection: `python3 network_utils.py`
4. Verify QR code content (scan it)
5. Check network connectivity from phone
