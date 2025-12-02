#!/usr/bin/env python3
"""
Quick server status checker
"""
import socket
import sys

def check_port(host, port):
    """Check if a port is open"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception as e:
        return False, str(e)

def main():
    port = 5000
    
    print("="*60)
    print("🔍 SERVER STATUS CHECKER")
    print("="*60)
    
    # Check common ports
    ports_to_check = [5000, 5001, 8080]
    
    for port in ports_to_check:
        print(f"\n📡 Checking port {port}...")
        
        # Check localhost
        localhost_open = check_port('127.0.0.1', port)
        print(f"   localhost (127.0.0.1): {'✅ OPEN' if localhost_open else '❌ CLOSED'}")
        
        # Check 0.0.0.0 (all interfaces)
        all_interfaces_open = check_port('0.0.0.0', port)
        print(f"   0.0.0.0 (all interfaces): {'✅ OPEN' if all_interfaces_open else '❌ CLOSED'}")
        
        if localhost_open:
            print(f"\n✅ Server is running on port {port}!")
            print(f"   Access at: http://localhost:{port}")
            print(f"   Access at: http://127.0.0.1:{port}")
            return port
    
    print("\n❌ No server found on common ports (5000, 5001, 8080)")
    print("\n💡 Make sure server is running:")
    print("   python server.py --host 0.0.0.0 --port 5000")
    
    return None

if __name__ == "__main__":
    main()
