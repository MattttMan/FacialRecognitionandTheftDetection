# ✅ Server Now Uses Port 5001 (Default)

## What Changed

- **Default port changed:** `5000` → `5001`
- **Reason:** Avoids macOS AirPlay Receiver conflict
- **QR codes:** Will automatically use port 5001

## How to Start Server

### Option 1: Simple Start (Default: Port 5001)

```bash
python server.py
```

Server will start on: `http://0.0.0.0:5001`

### Option 2: Explicit Port

```bash
python server.py --host 0.0.0.0 --port 5001
```

### Option 3: Use Start Script

```bash
./start_server_port5001.sh
```

## Access URLs

After starting, access at:

- **Local:** `http://localhost:5001`
- **Network:** `http://127.0.0.1:5001`
- **Your IP:** `http://YOUR_IP:5001`

## QR Codes

QR codes will automatically:
- ✅ Detect your IP address
- ✅ Use port 5001
- ✅ Work from mobile devices

**Example QR code URL:**
```
http://10.104.2.212:5001/access/xK9mP3n...
```

## Testing

### Test 1: Check Server Status
```bash
python3 check_server.py
# Should show port 5001 is open
```

### Test 2: Access in Browser
```
http://127.0.0.1:5001
```

### Test 3: Check Debug Endpoint
```
http://localhost:5001/api/debug/qr_config
```

## If You Need Port 5000

If you disable AirPlay and want to use port 5000:

```bash
python server.py --host 0.0.0.0 --port 5000
```

Or change default back in `server.py`:
```python
port = 5000  # Change back to 5000
```

## Summary

| Item | Old | New |
|------|-----|-----|
| Default Port | 5000 | 5001 |
| Access URL | `http://localhost:5000` | `http://localhost:5001` |
| AirPlay Conflict | ❌ Yes | ✅ No |
| QR Codes | Manual port | ✅ Auto-detects port |

**You're all set!** Just start the server and it will use port 5001 automatically. 🚀
