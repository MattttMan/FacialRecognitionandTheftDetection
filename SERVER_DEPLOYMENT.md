# Server Deployment Guide

## Running on a Server (vast.ai, AWS, etc.)

The Person Tracking System can be run as a web server for remote access.

### Quick Start

```bash
cd /Users/matthewwulff/person-tracker
./run_server.sh
```

Or specify custom port:
```bash
./run_server.sh 8080
```

### Access the Web Interface

Once running, access the web interface at:
- **Local**: http://localhost:5000
- **Remote**: http://YOUR_SERVER_IP:5000

### For GPU Servers (vast.ai, etc.)

1. **SSH into your server**
2. **Clone/upload the project**
3. **Install dependencies**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

4. **For GPU support**, install PyTorch with CUDA:
   ```bash
   pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
   ```

5. **Run the server**:
   ```bash
   python server.py 5000 0.0.0.0
   ```

### Features

- **Web Interface**: View live video stream with person tracking
- **Real-time Stats**: FPS, track count, and system info
- **Remote Access**: Access from any device on the network
- **REST API**: `/stats` endpoint for programmatic access

### API Endpoints

- `GET /` - Web interface
- `GET /video_feed` - MJPEG video stream
- `GET /stats` - JSON statistics

### Port Forwarding (for remote access)

If running on a remote server, you may need to:
1. Open the port in firewall
2. Use SSH tunnel: `ssh -L 5000:localhost:5000 user@server`

### Production Deployment

For production, consider using:
- **Gunicorn** for WSGI server
- **Nginx** as reverse proxy
- **SSL/TLS** certificates for HTTPS

Example with Gunicorn:
```bash
pip install gunicorn
gunicorn -w 1 -b 0.0.0.0:5000 --threads 2 server:app
```

### Troubleshooting

- **Port already in use**: Change port: `./run_server.sh 8080`
- **Camera not found**: Check camera index in `config.py`
- **GPU not detected**: Verify CUDA installation and PyTorch CUDA build
- **Slow performance**: Reduce `FACE_RECOGNITION_INTERVAL` in config.py

