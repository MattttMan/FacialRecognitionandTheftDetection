#!/usr/bin/env python3
"""
Quick test script to verify port 5001 is accessible
"""
import socket
import sys
import time

def test_port(host, port):
    """Test if port is open and accessible"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception as e:
        return False, str(e)

def main():
    port = 5001
    print("="*60)
    print(f"🔍 Testing Port {port}")
    print("="*60)
    
    # Test localhost
    print(f"\n📡 Testing localhost:{port}...")
    if test_port('127.0.0.1', port):
        print(f"✅ Port {port} is OPEN and accessible!")
        print(f"✅ Server is running on http://127.0.0.1:{port}")
        return True
    else:
        print(f"❌ Port {port} is CLOSED or server not running")
        print(f"\n💡 To start server:")
        print(f"   cd /Users/matthewwulff/Desktop/person-tracker")
        print(f"   source venv/bin/activate")
        print(f"   python server.py {port} 0.0.0.0")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
