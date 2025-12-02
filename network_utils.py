"""
Network utility functions for automatic IP detection
"""
import socket
import platform
import subprocess


def get_local_ip():
    """
    Automatically detect the local network IP address
    Returns the IP address as a string, or None if not found
    """
    try:
        # Method 1: Try connecting to Google DNS (doesn't actually send data)
        # This is the most reliable cross-platform method
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.1)
        try:
            # Doesn't need to be reachable
            s.connect(('8.8.8.8', 80))
            ip = s.getsockname()[0]
            return ip
        except Exception:
            pass
        finally:
            s.close()
    except Exception:
        pass
    
    try:
        # Method 2: Get hostname and resolve it
        hostname = socket.gethostname()
        ip = socket.gethostbyname(hostname)
        # Filter out localhost addresses
        if ip and not ip.startswith('127.'):
            return ip
    except Exception:
        pass
    
    try:
        # Method 3: Platform-specific commands
        system = platform.system()
        
        if system == "Darwin" or system == "Linux":  # macOS or Linux
            # Use ifconfig to get IP
            result = subprocess.run(
                ['ifconfig'],
                capture_output=True,
                text=True,
                timeout=2
            )
            
            # Parse ifconfig output for inet addresses
            for line in result.stdout.split('\n'):
                line = line.strip()
                if line.startswith('inet ') and not line.startswith('inet 127.'):
                    # Extract IP address
                    parts = line.split()
                    if len(parts) >= 2:
                        ip = parts[1]
                        # Make sure it's a valid private IP
                        if ip.startswith(('192.168.', '10.', '172.')):
                            return ip
        
        elif system == "Windows":
            # Use ipconfig for Windows
            result = subprocess.run(
                ['ipconfig'],
                capture_output=True,
                text=True,
                timeout=2
            )
            
            # Parse ipconfig output
            for line in result.stdout.split('\n'):
                if 'IPv4' in line or 'IP Address' in line:
                    # Extract IP from line like "IPv4 Address. . . : 192.168.1.100"
                    parts = line.split(':')
                    if len(parts) >= 2:
                        ip = parts[1].strip()
                        # Check if it's a valid private IP
                        if ip and ip.startswith(('192.168.', '10.', '172.')):
                            return ip
    
    except Exception as e:
        print(f"Warning: Could not auto-detect IP using platform method: {e}")
    
    # Fallback: return None, will need manual configuration
    return None


def get_public_server_url(host='0.0.0.0', port=5000):
    """
    Get the public server URL for QR code generation
    
    Args:
        host: The host the server is binding to (default: 0.0.0.0)
        port: The port the server is listening on (default: 5000)
    
    Returns:
        Public server URL string (e.g., "http://192.168.1.100:5000")
    """
    # First check if PUBLIC_SERVER_URL is explicitly set in environment
    import os
    env_url = os.environ.get('PUBLIC_SERVER_URL')
    if env_url:
        print(f"✅ Using PUBLIC_SERVER_URL from environment: {env_url}")
        return env_url
    
    # Auto-detect local IP
    local_ip = get_local_ip()
    
    if local_ip:
        url = f"http://{local_ip}:{port}"
        print(f"🔍 Auto-detected local IP: {local_ip}")
        print(f"✅ QR codes will use: {url}")
        return url
    else:
        # Fallback to localhost (will show warning)
        print("⚠️  WARNING: Could not auto-detect local IP address!")
        print("⚠️  QR codes will use 'localhost' which only works on this machine.")
        print("⚠️  To fix: Set PUBLIC_SERVER_URL environment variable")
        print(f"⚠️  Example: export PUBLIC_SERVER_URL=\"http://YOUR_IP:{port}\"")
        return f"http://localhost:{port}"


def print_network_info(port=5000):
    """
    Print helpful network information for the user
    """
    local_ip = get_local_ip()
    
    print("\n" + "="*80)
    print("📡 NETWORK INFORMATION")
    print("="*80)
    
    if local_ip:
        print(f"✅ Local IP Address: {local_ip}")
        print(f"✅ Server accessible at: http://{local_ip}:{port}")
        print(f"✅ QR codes will work from: Any device on the same network")
        print(f"\n📱 Access from mobile:")
        print(f"   • Ensure phone is on same WiFi network")
        print(f"   • QR codes will contain: http://{local_ip}:{port}/access/...")
    else:
        print("⚠️  Could not detect local IP address")
        print(f"⚠️  Server will use: http://localhost:{port}")
        print(f"⚠️  QR codes will only work on this machine")
        print(f"\n🔧 To fix:")
        print(f"   export PUBLIC_SERVER_URL=\"http://YOUR_IP:{port}\"")
    
    print("="*80 + "\n")


if __name__ == "__main__":
    # Test the functions
    print("Testing network detection...")
    ip = get_local_ip()
    print(f"Detected IP: {ip}")
    
    url = get_public_server_url(port=5000)
    print(f"Public URL: {url}")
    
    print_network_info(port=5000)
