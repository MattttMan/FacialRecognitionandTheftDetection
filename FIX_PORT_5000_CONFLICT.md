# Fix: Port 5000 Conflict with macOS AirPlay

## Problem

macOS AirPlay Receiver uses port 5000 by default, blocking your Flask server.

**Evidence:**
- Error: HTTP 403 Forbidden
- Server header shows: `AirTunes/870.14.1`
- Your Flask server can't bind to port 5000

## Solution 1: Disable AirPlay Receiver (Recommended)

### Steps:

1. **Open System Settings**
   - Click Apple menu → System Settings

2. **Go to General → AirDrop & Handoff**
   - Or search for "AirPlay Receiver"

3. **Disable AirPlay Receiver**
   - Turn OFF "AirPlay Receiver"
   - Or uncheck "Allow AirPlay for..."

4. **Restart your Flask server**
   ```bash
   python server.py --host 0.0.0.0 --port 5000
   ```

5. **Test access**
   ```
   http://127.0.0.1:5000
   ```

## Solution 2: Use Different Port (Quick Fix)

If you can't disable AirPlay, use a different port:

```bash
# Start server on port 5001 instead
python server.py --host 0.0.0.0 --port 5001
```

Then access:
```
http://127.0.0.1:5001
```

**Note:** If you change the port, you'll need to:
- Update QR codes to use new port
- Update mobile app to use new port
- Or set `PUBLIC_SERVER_URL` with new port

## Solution 3: Change AirPlay Port (Advanced)

If you need both AirPlay and your server:

1. **Disable AirPlay Receiver** (temporarily)
2. **Start your Flask server** on port 5000
3. **Re-enable AirPlay** - it will use a different port automatically

Or use Terminal to change AirPlay port (requires admin):
```bash
# This is complex and not recommended
# Better to just disable AirPlay or use different port
```

## Verify Fix

After disabling AirPlay, test:

```bash
# Check what's on port 5000
lsof -i :5000

# Should show your Python process, not AirTunes
```

Then access:
```
http://127.0.0.1:5000
```

Should work! ✅

## Quick Test Script

```bash
#!/bin/bash
echo "Checking port 5000..."

if lsof -i :5000 | grep -q "AirTunes"; then
    echo "❌ AirPlay is using port 5000"
    echo "💡 Solution: Disable AirPlay Receiver in System Settings"
    echo "   Or use: python server.py --host 0.0.0.0 --port 5001"
else
    echo "✅ Port 5000 is available"
    echo "✅ Your Flask server should work"
fi
```

## Summary

| Issue | Solution |
|-------|----------|
| Port 5000 blocked by AirPlay | Disable AirPlay Receiver in System Settings |
| Need AirPlay enabled | Use port 5001 for Flask server |
| Want both | Disable AirPlay, start Flask, re-enable AirPlay |

**Most Common Fix:** Disable AirPlay Receiver → Restart Flask server → Access works!
