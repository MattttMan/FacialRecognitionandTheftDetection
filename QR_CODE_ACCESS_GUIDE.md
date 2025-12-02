# QR Code Access System - Complete Guide

## Table of Contents
1. [Overview](#overview)
2. [How It Works](#how-it-works)
3. [Setup Instructions](#setup-instructions)
4. [What Users Can Do](#what-users-can-do)
5. [Access Methods](#access-methods)
6. [Security Features](#security-features)
7. [Configuration Options](#configuration-options)
8. [Troubleshooting](#troubleshooting)
9. [Best Practices](#best-practices)

---

## Overview

The QR Code Access System allows authorized personnel (managers, staff, security) to access your surveillance system's data from their mobile devices by simply scanning a QR code. No app installation required - everything works through their mobile browser.

### Key Features
- ✅ **Instant Mobile Access** - Scan and go, no app required
- 🔐 **Secure Authentication** - Unique 32-byte cryptographic keys per person
- 📱 **Mobile-Friendly Interface** - Optimized for phones and tablets
- 🎯 **Granular Control** - Activate/deactivate access without deleting accounts
- 📊 **Audit Trail** - Track who accessed the system and when
- 🌐 **Flexible Deployment** - Works on local networks or over the internet

---

## How It Works

### The Flow (Simple Explanation)

```
1. Admin adds authorized person → System generates unique access key
                                    ↓
2. System creates QR code → QR code contains URL with access key
                                    ↓
3. Person scans QR code → Opens URL in mobile browser
                                    ↓
4. System validates key → Grants or denies access based on status
                                    ↓
5. Person sees dashboard → Can view cameras, alerts, people data
```

### Technical Details

#### 1. **Access Key Generation**
When you add a person through the Store Management page:
```python
# System generates a cryptographically secure 32-byte access key
access_key = secrets.token_urlsafe(32)
# Example: "xK9mP3nQ7wR2vT5yU8jH4bN6cF1dG0eA2sD4fG6hJ8k"
```

#### 2. **QR Code Creation**
The system creates a QR code containing an access URL:
```
URL Format: http://your-server:5000/access/[access_key]
Example: http://surveillance.mystore.com/access/xK9mP3nQ7wR2vT5yU8jH4bN6cF1dG0eA2sD4fG6hJ8k

QR Code is saved to: data/qr_codes/qr_[person_id].png
```

#### 3. **Scanning Process**
When someone scans the QR code with their phone:
- 📱 Phone's camera reads the QR code
- 🔍 QR code is decoded to the access URL
- 🌐 Phone's browser opens the URL
- 🔐 Server receives the access key and validates it

#### 4. **Validation & Access**
The server checks:
1. ✅ **Does the access key exist in database?**
2. ✅ **Is the person's account active?**
3. ✅ **Update last access timestamp**

**Three possible outcomes:**
- ✅ **Valid & Active** → Welcome page + access to dashboard
- ⚠️ **Valid but Inactive** → "Your access has been deactivated" message
- ❌ **Invalid Key** → "Access denied" message

---

## Setup Instructions

### 1. Basic Setup (Local Network Only)

This setup allows access only on your local network (e.g., store WiFi).

```bash
# 1. Start the server normally
python server.py

# 2. QR codes will use: http://localhost:5000/access/...
# This works for testing on the same computer
```

**For access from other devices on the same network:**

```bash
# 1. Find your computer's local IP address
# On Mac/Linux:
ifconfig | grep "inet " | grep -v 127.0.0.1
# On Windows:
ipconfig

# 2. Start server with your local IP
python server.py --host 192.168.1.100 --port 5000

# 3. QR codes will now work on any device connected to the same WiFi
```

### 2. Production Setup (Internet Access)

This setup allows access from anywhere on the internet.

#### Option A: Using Public IP

```bash
# 1. Set up port forwarding on your router
#    Forward external port 5000 to internal port 5000 on server machine

# 2. Find your public IP
curl ifconfig.me
# Example output: 45.123.45.67

# 3. Set environment variable
export PUBLIC_SERVER_URL="http://45.123.45.67:5000"

# 4. Start server to accept connections from anywhere
python server.py --host 0.0.0.0 --port 5000

# QR codes will now use: http://45.123.45.67:5000/access/...
```

#### Option B: Using Domain Name (Recommended)

```bash
# 1. Get a domain name (e.g., from Namecheap, GoDaddy)
#    Point it to your server's public IP
#    Example: surveillance.mystore.com → 45.123.45.67

# 2. Set environment variable
export PUBLIC_SERVER_URL="http://surveillance.mystore.com"

# 3. Start server
python server.py --host 0.0.0.0 --port 5000

# QR codes will use: http://surveillance.mystore.com/access/...
```

#### Option C: Using HTTPS with SSL (Most Secure)

```bash
# 1. Get SSL certificate (free from Let's Encrypt)
# 2. Set up reverse proxy (nginx/Apache) with SSL
# 3. Set environment variable
export PUBLIC_SERVER_URL="https://surveillance.mystore.com"

# 4. Start server (nginx will handle SSL, forward to this)
python server.py --host 127.0.0.1 --port 5000

# QR codes will use: https://surveillance.mystore.com/access/...
```

### 3. Using a .env File (Recommended for Production)

Create a `.env` file in your project directory:

```bash
# .env
PUBLIC_SERVER_URL=https://surveillance.mystore.com
```

Then use a library like `python-dotenv` to load it:

```bash
# Install python-dotenv
pip install python-dotenv

# The config.py already reads from environment variables
# Just set PUBLIC_SERVER_URL in your .env file
```

---

## What Users Can Do

Once authorized users scan the QR code and access the system, they can:

### 1. **View Live Camera Feeds**
- See all active camera feeds in real-time
- Multi-camera view with customizable layouts
- Full-screen individual cameras

### 2. **Person Tracking Dashboard**
- View all detected persons in the store
- See person IDs, entry times, duration in store
- Track movement paths across cameras
- View person history and frequency

### 3. **Face Recognition Data**
- See identified known persons
- View unknown persons for later identification
- Access to face recognition confidence scores
- Historical visit data

### 4. **Shoplifting Alerts**
- Real-time shoplifting detection alerts
- VLM analysis results with confidence scores
- View flagged incidents
- Access recorded footage of incidents

### 5. **Store Analytics**
- Total person count over time
- Peak hours and foot traffic patterns
- Average time spent in store
- Known vs unknown visitor ratios

### 6. **System Status**
- Camera connectivity status
- Detection system status (enabled/disabled)
- VLM API connection status
- System performance metrics

### What Users CANNOT Do

For security, mobile QR code users have **read-only access**:
- ❌ Cannot modify store settings
- ❌ Cannot add/remove authorized persons
- ❌ Cannot delete database records
- ❌ Cannot change detection settings
- ❌ Cannot access server configuration

---

## Access Methods

There are **three ways** for authorized persons to access the system:

### Method 1: Scan QR Code (Easiest)

1. Open camera app on phone
2. Point at QR code
3. Tap the notification/link that appears
4. Instant access ✅

**Works with:**
- iPhone (iOS 11+)
- Android (Android 8+)
- Most QR reader apps

### Method 2: Manual URL Entry

If QR code isn't available:

1. Type the URL in browser:
   ```
   http://your-server:5000/access/[access_key]
   ```
2. Copy-paste the access key when provided
3. Bookmark for quick access

### Method 3: Share via Link

1. Admin downloads QR code image
2. Share via:
   - 📧 Email attachment
   - 💬 Text message / WhatsApp
   - 📄 Print on paper
   - 🔗 Share URL directly

---

## Security Features

### 1. **Cryptographic Access Keys**
- 32-byte secure random keys (256 bits of entropy)
- Computationally infeasible to guess
- Unique per person, never reused

### 2. **Access Control**
- Admins can activate/deactivate access instantly
- No need to delete accounts when access is temporary
- Deleted accounts = immediate access revocation

### 3. **Audit Trail**
Every access is logged:
- Who accessed the system
- When they accessed it
- From what IP address (logged by server)

### 4. **No Password Required**
- Keys act as passwordless authentication
- No weak passwords to compromise
- No password reset vulnerabilities

### 5. **Transport Security Options**
- Support for HTTPS (encrypted connections)
- Works with VPN for additional security layer
- Can be restricted to specific IP ranges

### 6. **Time-Limited Access**
- Keys can be deactivated on a schedule (manual for now)
- Temporary access for contractors, auditors, etc.
- Historical access preserved even after deactivation

---

## Configuration Options

### 🎉 NEW: Automatic IP Detection

**The system now automatically detects your local IP!** No manual configuration needed for local network access.

#### How It Works:
1. Start the server: `python server.py --host 0.0.0.0 --port 5000`
2. System auto-detects your IP (e.g., `192.168.1.100`)
3. QR codes are automatically generated with the correct IP
4. Works on any device on the same WiFi network! ✅

#### What You'll See:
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
```

### Manual Override (Optional)

You can still manually set the URL if needed:

```bash
# Internet access with public IP
export PUBLIC_SERVER_URL="http://45.123.45.67:5000"
python server.py --host 0.0.0.0

# Internet access with domain
export PUBLIC_SERVER_URL="http://surveillance.mystore.com"
python server.py --host 0.0.0.0

# Secure HTTPS access
export PUBLIC_SERVER_URL="https://surveillance.mystore.com"
python server.py

# Custom port
export PUBLIC_SERVER_URL="http://mystore.com:8080"
python server.py --port 8080
```

See [AUTO_IP_DETECTION.md](AUTO_IP_DETECTION.md) for more details.

### Checking Current Configuration

When you add a person, the console will show:

```
[QR Code] Using public URL: https://surveillance.mystore.com/access/xK9m...
```

or

```
[QR Code] Using local URL: http://localhost:5000/access/xK9m...
```

---

## Troubleshooting

### Problem: QR Code Scans But Page Won't Load

**Causes:**
- Server not accessible from phone's network
- Wrong URL in QR code
- Firewall blocking connections

**Solutions:**
1. Check if phone is on same network as server (for local setup)
2. For internet access, verify port forwarding is configured
3. Test URL in phone's browser manually
4. Check server logs for connection attempts

### Problem: "Access Denied" Message

**Causes:**
- Invalid access key
- Person was deleted from system
- Database corruption

**Solutions:**
1. Re-generate QR code for the person
2. Check if person exists in Store Management
3. Verify database integrity

### Problem: "Access Deactivated" Message

**Cause:**
- Person's account is set to inactive

**Solution:**
1. Go to Store Management page
2. Find the person
3. Click "Activate" button

### Problem: QR Code Not Generating

**Causes:**
- Missing `qrcode` library
- File permission issues
- Disk space issues

**Solutions:**
```bash
# Install missing library
pip install qrcode[pil]

# Check directory permissions
ls -la data/qr_codes/

# Check disk space
df -h
```

### Problem: QR Code Works Locally But Not on Internet

**Cause:**
- PUBLIC_SERVER_URL not set correctly
- Port forwarding not configured
- Firewall blocking external connections

**Solutions:**
1. Set PUBLIC_SERVER_URL to your public IP/domain
2. Configure router port forwarding:
   - External port: 5000 → Internal port: 5000 (server machine)
3. Check firewall rules:
   ```bash
   # Allow port 5000 (example for Ubuntu/Debian)
   sudo ufw allow 5000/tcp
   ```

### Problem: QR Code Shows Old URL After Configuration Change

**Cause:**
- QR codes are generated once and saved

**Solution:**
1. Delete the person
2. Re-add them (new QR code will be generated with new URL)
3. Or manually regenerate QR code:
   ```bash
   # Delete old QR codes
   rm -rf data/qr_codes/
   
   # Re-add persons to regenerate QR codes
   ```

---

## Best Practices

### For Administrators

1. **Use HTTPS in Production**
   - Encrypts all data in transit
   - Prevents man-in-the-middle attacks
   - Required for payment card industry compliance

2. **Regular Access Audits**
   - Review who has access monthly
   - Deactivate unused accounts
   - Delete accounts of former employees immediately

3. **Secure QR Code Distribution**
   - Send QR codes via secure channels (encrypted email)
   - Don't post publicly
   - Regenerate if compromised

4. **Backup QR Codes**
   - Keep backup of `data/qr_codes/` directory
   - Document which QR belongs to whom
   - Store securely (encrypted storage)

5. **Monitor Access Logs**
   - Check last access times regularly
   - Investigate unusual access patterns
   - Keep logs for compliance

### For End Users

1. **Keep Access Private**
   - Don't share your QR code with others
   - Don't post screenshots online
   - Report lost/stolen devices immediately

2. **Bookmark for Quick Access**
   - Save the access URL in browser favorites
   - No need to re-scan every time

3. **Use Secure Networks**
   - Prefer WiFi over cellular when viewing
   - Use VPN on public WiFi
   - Avoid accessing from untrusted networks

4. **Clear Browser History on Shared Devices**
   - Don't save access URL on shared computers
   - Use private/incognito mode
   - Log out when done (if logout feature available)

---

## Database Schema

For developers and advanced users:

### `authorized_persons` Table

```sql
CREATE TABLE authorized_persons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    email TEXT,
    role TEXT,
    access_key TEXT UNIQUE NOT NULL,
    qr_code_path TEXT,
    active BOOLEAN DEFAULT 1,
    last_access_time DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (store_id) REFERENCES stores(id)
);
```

**Key Fields:**
- `access_key`: The unique authentication token
- `qr_code_path`: File path to saved QR code image
- `active`: Boolean flag for access control
- `last_access_time`: Tracks when person last accessed system

---

## API Endpoints

### Add Person & Generate QR Code
```
POST /api/store/add_person
Content-Type: application/json

{
    "name": "John Smith",
    "email": "john@store.com",
    "role": "Manager"
}

Response:
{
    "success": true,
    "access_key": "xK9mP3nQ7wR2vT5yU8jH4bN6cF1dG0eA2sD4fG6hJ8k",
    "person_id": 1
}
```

### Serve QR Code Image
```
GET /store_qr/<person_id>

Returns: PNG image (150x150 pixels)
```

### Access Validation Endpoint
```
GET /access/<access_key>

Returns: 
- 200 OK + HTML page (valid & active)
- 403 Forbidden (valid but inactive)
- 401 Unauthorized (invalid key)
```

### Toggle Person Status
```
POST /api/store/toggle_person
Content-Type: application/json

{
    "person_id": 1
}

Response:
{
    "success": true
}
```

### Delete Person
```
POST /api/store/delete_person
Content-Type: application/json

{
    "person_id": 1
}

Response:
{
    "success": true
}
```

---

## Quick Reference

### Essential Commands

```bash
# Start server for local access only
python server.py

# Start server for network access
python server.py --host 0.0.0.0 --port 5000

# Set public URL and start
export PUBLIC_SERVER_URL="http://your-domain.com"
python server.py --host 0.0.0.0

# Check what URL QR codes will use
echo $PUBLIC_SERVER_URL
# If empty, will use server's host:port
```

### Essential File Locations

```
data/
├── store.db              # Store and authorized persons database
├── database.db           # Main person tracking database
└── qr_codes/            # QR code images
    ├── qr_1.png         # Person ID 1's QR code
    ├── qr_2.png         # Person ID 2's QR code
    └── ...
```

### Essential URLs

```
Dashboard:            http://server:5000/
Store Management:     http://server:5000/store
QR Code Access:       http://server:5000/access/{access_key}
QR Code Image:        http://server:5000/store_qr/{person_id}
```

---

## Support & Further Help

### Common Questions

**Q: Can multiple people use the same QR code?**
A: No, each QR code is unique to one person. Generate separate codes for each user.

**Q: Do QR codes expire?**
A: No, they remain valid until the person is deleted or deactivated.

**Q: Can I print QR codes?**
A: Yes! Download the PNG and print it. Works great for ID badges.

**Q: What if someone's phone can't scan QR codes?**
A: Share the access URL directly - they can type/paste it in their browser.

**Q: Is there a mobile app?**
A: No app needed - everything works in the mobile browser.

**Q: Can I limit access to certain cameras only?**
A: Currently, all authorized users see all cameras. Role-based permissions may be added in future.

### Getting Help

1. Check server logs: `tail -f server.log`
2. Check database: `sqlite3 data/store.db "SELECT * FROM authorized_persons;"`
3. Test access URL manually in browser
4. Review this guide's troubleshooting section

---

## Version History

- **v1.0** - Initial QR code access system
- **v1.1** - Added PUBLIC_SERVER_URL configuration for flexible deployment
- **v1.2** - Added audit trail (last access time)
- **v1.3** - Added activate/deactivate without deletion

---

## License & Credits

Part of the Person Tracking and Surveillance System
Developed for retail security and business analytics

