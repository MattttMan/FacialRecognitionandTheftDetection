# Automatic IP Detection for QR Codes

## Overview

Your system now **automatically detects your local network IP** and uses it for QR code generation. No manual configuration needed! 🎉

## How It Works

### 1. **Automatic Detection**
When you start the server, it automatically:
- Detects your computer's local IP address (e.g., `192.168.1.100`)
- Uses this IP for all QR code generation
- Shows you the detected IP in the startup messages

### 2. **What You'll See**

When you start the server:

```bash
python server.py --host 0.0.0.0 --port 5000
```

You'll see output like:

```
================================================================================
📡 NETWORK INFORMATION
================================================================================
✅ Local IP Address: 192.168.1.100
✅ Server accessible at: http://192.168.1.100:5000
✅ QR codes will work from: Any device on the same network

📱 Access from mobile:
   • Ensure phone is on same WiFi network
   • QR codes will contain: http://192.168.1.100:5000/access/...
================================================================================

🌐 Server running on http://192.168.1.100:5000
🌐 Also accessible via http://0.0.0.0:5000

📱 Access from browser:
   • Local: http://localhost:5000
   • Network: http://192.168.1.100:5000
```

### 3. **QR Code Generation**

When you add a person in Store Management, you'll see:

```
✅ [QR Code] Generated with URL: http://192.168.1.100:5000/access/xK9mP3n...
```

This QR code will work on **any device on the same WiFi network**!

## Usage

### Normal Usage (Automatic)

Just start the server normally:

```bash
python server.py --host 0.0.0.0 --port 5000
```

That's it! The system automatically:
1. Detects your IP
2. Uses it for QR codes
3. Shows you the network info

### Manual Override (Optional)

If you want to override the auto-detected IP (e.g., for a public domain):

```bash
export PUBLIC_SERVER_URL="https://surveillance.mystore.com"
python server.py --host 0.0.0.0 --port 5000
```

The system will use your manual setting instead of auto-detection.

## Detection Methods

The system tries multiple methods to find your IP (in order):

1. **Socket Connection Method** (most reliable)
   - Creates a UDP socket to Google DNS
   - Gets the local IP used for external connections
   - Works on all platforms

2. **Hostname Resolution**
   - Resolves your hostname to IP
   - Filters out localhost addresses

3. **Platform-Specific Commands**
   - macOS/Linux: Uses `ifconfig`
   - Windows: Uses `ipconfig`
   - Parses output for private network IPs

## Troubleshooting

### Issue: "Could not auto-detect local IP address"

**Solution 1: Check Network Connection**
```bash
# Make sure you're connected to WiFi
ping 8.8.8.8
```

**Solution 2: Manual Override**
```bash
# Find your IP manually
ifconfig | grep "inet " | grep -v 127.0.0.1  # Mac/Linux
ipconfig  # Windows

# Set it manually
export PUBLIC_SERVER_URL="http://YOUR_IP:5000"
python server.py --host 0.0.0.0 --port 5000
```

### Issue: QR Code Has Wrong IP

**Cause:** QR code was generated before IP was detected

**Solution:** Regenerate QR codes
1. Go to Store Management: http://localhost:5000/store
2. Delete the person
3. Add them again
4. New QR code will have correct IP

### Issue: Multiple Network Interfaces

If you have multiple network connections (WiFi + Ethernet + VPN), the system prioritizes:
1. Active internet-facing connection
2. Private network ranges (192.168.x.x, 10.x.x.x, 172.16-31.x.x)

To force a specific IP:
```bash
export PUBLIC_SERVER_URL="http://192.168.1.100:5000"
```

## Testing the Auto-Detection

Test if the system can detect your IP:

```bash
python network_utils.py
```

Output:
```
Testing network detection...
Detected IP: 192.168.1.100
🔍 Auto-detected local IP: 192.168.1.100
✅ QR codes will use: http://192.168.1.100:5000
Public URL: http://192.168.1.100:5000

================================================================================
📡 NETWORK INFORMATION
================================================================================
✅ Local IP Address: 192.168.1.100
✅ Server accessible at: http://192.168.1.100:5000
✅ QR codes will work from: Any device on the same network
...
```

## Network Requirements

For QR codes to work from mobile devices:

1. **Same WiFi Network**
   - Phone must be on same WiFi as server
   - Corporate networks may block device-to-device communication

2. **Firewall Settings**
   - Port 5000 must be open
   - Python must be allowed through firewall

3. **Router Settings**
   - Some routers have "AP Isolation" - must be disabled
   - Enterprise routers may require port forwarding

## Examples

### Home Network (Automatic)
```bash
# Just start the server
python server.py --host 0.0.0.0 --port 5000

# Auto-detects: 192.168.1.100
# QR codes: http://192.168.1.100:5000/access/...
# ✅ Works on home WiFi
```

### Office Network (Automatic)
```bash
# Start the server
python server.py --host 0.0.0.0 --port 5000

# Auto-detects: 10.0.5.23
# QR codes: http://10.0.5.23:5000/access/...
# ✅ Works on office network
```

### Public Access (Manual Override)
```bash
# Set public domain
export PUBLIC_SERVER_URL="https://surveillance.mystore.com"
python server.py --host 0.0.0.0 --port 5000

# QR codes: https://surveillance.mystore.com/access/...
# ✅ Works from anywhere with internet
```

### Development (Localhost Only)
```bash
# Don't bind to 0.0.0.0
python server.py --host 127.0.0.1 --port 5000

# Auto-detects: 192.168.1.100
# QR codes: http://192.168.1.100:5000/access/...
# ⚠️  QR codes won't work because server only accepts localhost
# Solution: Use --host 0.0.0.0
```

## Comparison: Before vs After

### Before (Manual Configuration) ❌
```bash
# Step 1: Find IP manually
ifconfig | grep "inet "

# Step 2: Set environment variable
export PUBLIC_SERVER_URL="http://192.168.1.100:5000"

# Step 3: Start server
python server.py --host 0.0.0.0 --port 5000

# Step 4: Generate QR codes
# Step 5: If IP changes, regenerate all QR codes
```

### After (Automatic) ✅
```bash
# Just start the server
python server.py --host 0.0.0.0 --port 5000

# System handles everything automatically!
```

## Advanced: Custom Port

If using a different port:

```bash
# The system automatically detects the port too
python server.py --host 0.0.0.0 --port 8080

# Auto-detects: http://192.168.1.100:8080
# QR codes: http://192.168.1.100:8080/access/...
```

## Security Note

The auto-detected IP is your **local network IP**, not your public internet IP. This means:

- ✅ QR codes work on same WiFi network (private)
- ❌ QR codes don't work from outside your network (secure!)

For public internet access, you need:
1. Port forwarding on router
2. Dynamic DNS or static public IP
3. Manual override: `export PUBLIC_SERVER_URL="http://your-public-ip:5000"`

## Summary

| Scenario | Command | Result |
|----------|---------|--------|
| Home/Office WiFi | `python server.py --host 0.0.0.0` | ✅ Auto-detects, works perfectly |
| Public Access | `export PUBLIC_SERVER_URL="https://..." && python server.py --host 0.0.0.0` | ✅ Uses your domain |
| Testing Locally | `python server.py` (default host) | ⚠️ Won't accept external connections |
| Custom Port | `python server.py --host 0.0.0.0 --port 8080` | ✅ Auto-detects with correct port |

The system is now **plug-and-play** - just start the server and generate QR codes! 🚀
