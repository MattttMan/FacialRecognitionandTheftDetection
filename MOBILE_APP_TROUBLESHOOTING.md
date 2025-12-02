# Mobile App Connection Troubleshooting Guide

## Quick Diagnostic Checklist

### ✅ Server Setup
- [ ] Server running on `0.0.0.0` (not `127.0.0.1`)
- [ ] Port 5000 is not blocked by firewall
- [ ] Server shows "Running on all addresses"
- [ ] PUBLIC_SERVER_URL is set correctly in config.py

### ✅ Network Setup
- [ ] Phone and computer on same WiFi network
- [ ] Can ping computer from phone
- [ ] Firewall allows incoming connections
- [ ] Router allows local network communication

### ✅ QR Code Setup
- [ ] QR code generated with correct PUBLIC_SERVER_URL
- [ ] QR code contains full URL with access key
- [ ] Access key is valid in database

---

## Issue 1: Connection Refused / Cannot Connect

### Symptoms:
```
Connection Error: Failed to validate access key
Network request failed
```

### Solutions:

#### A. Server Not Accessible from Network

**Test connection:**
```bash
# Get your computer's IP address
# On Mac/Linux:
ifconfig | grep "inet " | grep -v 127.0.0.1

# On Windows:
ipconfig

# Example output: 192.168.1.100
```

**Test from phone's browser:**
```
http://192.168.1.100:5000/api/validate_access?access_key=test
```

**If this fails:**

1. **Restart server with correct host:**
   ```bash
   # Stop current server (Ctrl+C)
   
   # Start with network access:
   python server.py --host 0.0.0.0 --port 5000
   ```

2. **Check firewall (Mac):**
   ```bash
   # Allow Python through firewall
   sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add $(which python3)
   sudo /usr/libexec/ApplicationFirewall/socketfilterfw --unblockapp $(which python3)
   ```

3. **Check firewall (Windows):**
   - Windows Defender Firewall → Allow an app
   - Add Python and allow private networks

#### B. Wrong URL in QR Code

**Problem:** QR code contains `localhost` or `127.0.0.1`

**Fix:**
```bash
# 1. Set PUBLIC_SERVER_URL before generating QR codes
export PUBLIC_SERVER_URL="http://192.168.1.100:5000"

# 2. Start server
python server.py --host 0.0.0.0 --port 5000

# 3. Generate new QR codes in Store Management
# Old QR codes with localhost won't work from phone!
```

---

## Issue 2: CORS Errors

### Symptoms:
```
Access to fetch blocked by CORS policy
```

### Solution:
Add CORS support to server.py:

```bash
pip install flask-cors
```

Then add to server.py at the top:
```python
from flask_cors import CORS
```

And after `self.app = Flask(__name__)`:
```python
CORS(self.app, resources={r"/api/*": {"origins": "*"}})
```

---

## Issue 3: SSL/HTTPS Issues

### Symptoms:
```
Network request failed
cleartext not permitted
```

### Solutions:

#### Android (Cleartext Traffic):
Add to `android/app/src/main/AndroidManifest.xml`:
```xml
<application
    android:usesCleartextTraffic="true"
    ...>
```

#### iOS (App Transport Security):
Add to `ios/YourApp/Info.plist`:
```xml
<key>NSAppTransportSecurity</key>
<dict>
    <key>NSAllowsArbitraryLoads</key>
    <true/>
</dict>
```

---

## Issue 4: Invalid Access Key

### Symptoms:
```json
{
  "success": false,
  "message": "Invalid access key"
}
```

### Solutions:

1. **Check access key in database:**
   ```bash
   sqlite3 data/store.db "SELECT id, name, access_key, is_active FROM authorized_persons;"
   ```

2. **Verify QR code content:**
   - Scan QR code with regular QR reader app
   - Should show URL like: `http://192.168.1.100:5000/access/xK9mP3nQ7w...`
   - Copy the access key part (everything after `/access/`)

3. **Test access key manually:**
   ```bash
   # In browser:
   http://192.168.1.100:5000/api/validate_access?access_key=PASTE_KEY_HERE
   ```

---

## Issue 5: Access Deactivated

### Symptoms:
```json
{
  "success": false,
  "message": "Access deactivated"
}
```

### Solution:
Reactivate the person in Store Management:
1. Go to http://localhost:5000/store
2. Find the person
3. Click "Activate" button

---

## Testing API Endpoints

### Test 1: Validate Access
```bash
curl "http://192.168.1.100:5000/api/validate_access?access_key=YOUR_KEY"
```

Expected response:
```json
{
  "success": true,
  "person": {...},
  "store": {...}
}
```

### Test 2: Get Store Info
```bash
curl "http://192.168.1.100:5000/api/store/info?access_key=YOUR_KEY"
```

### Test 3: Get Persons
```bash
curl "http://192.168.1.100:5000/api/persons?access_key=YOUR_KEY"
```

### Test 4: Get Stats
```bash
curl "http://192.168.1.100:5000/stats?access_key=YOUR_KEY"
```

---

## Complete Setup Verification

### Step-by-Step Test:

1. **Get your computer's IP:**
   ```bash
   ifconfig | grep "inet " | grep -v 127.0.0.1
   # Example: 192.168.1.100
   ```

2. **Set PUBLIC_SERVER_URL:**
   ```bash
   export PUBLIC_SERVER_URL="http://192.168.1.100:5000"
   ```

3. **Start server:**
   ```bash
   python server.py --host 0.0.0.0 --port 5000
   ```

4. **Generate QR code:**
   - Open http://localhost:5000/store
   - Add a test person
   - Download QR code

5. **Test QR code URL:**
   - Open QR code image
   - Scan with any QR reader
   - Should show: `http://192.168.1.100:5000/access/...`
   - If shows `localhost`, regenerate with correct PUBLIC_SERVER_URL

6. **Test from phone browser:**
   - Open phone browser
   - Go to: `http://192.168.1.100:5000/api/validate_access?access_key=YOUR_KEY`
   - Should see JSON success response

7. **Test mobile app:**
   - Scan QR code with your React Native app
   - Should authenticate successfully

---

## Common Mistakes

1. ❌ Server running on `localhost` instead of `0.0.0.0`
2. ❌ QR code generated before setting PUBLIC_SERVER_URL
3. ❌ Phone on different WiFi network
4. ❌ Firewall blocking port 5000
5. ❌ Using `127.0.0.1` in QR code
6. ❌ Access key deactivated in database
7. ❌ Missing API routes (now fixed!)

---

## Debug Mode for React Native App

Add this to your QRScanner component:

```javascript
const handleQRCodeRead = async (event) => {
  const scannedUrl = event.nativeEvent.codeStringValue;
  
  // DEBUG: Log the scanned URL
  console.log('Scanned URL:', scannedUrl);
  Alert.alert('Debug', `Scanned: ${scannedUrl}`);
  
  try {
    const accessKey = scannedUrl.split('/access/')[1];
    console.log('Access Key:', accessKey);
    
    const serverUrl = scannedUrl.split('/access/')[0];
    console.log('Server URL:', serverUrl);
    
    // Test connection
    console.log('Testing connection to:', `${serverUrl}/api/validate_access`);
    
    const response = await axios.get(`${serverUrl}/api/validate_access`, {
      params: { access_key: accessKey },
      timeout: 10000 // 10 second timeout
    });
    
    console.log('Response:', response.data);
    
    // ... rest of code
  } catch (error) {
    console.error('Full error:', error);
    console.error('Error response:', error.response?.data);
    Alert.alert('Error Details', JSON.stringify({
      message: error.message,
      response: error.response?.data,
      status: error.response?.status
    }, null, 2));
  }
};
```

---

## Still Having Issues?

### Enable Server Debug Logging:

Add to server.py before running routes:
```python
@self.app.before_request
def log_request_info():
    print('=== REQUEST ===')
    print(f'Path: {request.path}')
    print(f'Method: {request.method}')
    print(f'Args: {request.args}')
    print(f'Remote Address: {request.remote_addr}')
    print('===============')
```

This will show every request the server receives, helping you debug connection issues.

---

## Quick Fix Commands

```bash
# Stop any running server
pkill -f "python server.py"

# Set environment and restart
export PUBLIC_SERVER_URL="http://$(ifconfig | grep "inet " | grep -v 127.0.0.1 | head -1 | awk '{print $2}'):5000"
echo "Server will be accessible at: $PUBLIC_SERVER_URL"

# Start server
python server.py --host 0.0.0.0 --port 5000

# In another terminal, test it:
curl "http://localhost:5000/api/validate_access?access_key=test"
```

The new API endpoints are now in your server - restart it and try again! 🚀
