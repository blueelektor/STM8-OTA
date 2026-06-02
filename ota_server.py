#!/usr/bin/env python3
"""
OTA Server for STM8 Firmware Upload via ESP32
PC-side Python script for sending firmware to ESP32 over WiFi

Requirements:
- Python 3.10+
- socket library (built-in)
"""

import socket
import argparse
import os
import sys
import time
from pathlib import Path


class OTAServer:
    """OTA Server to handle firmware upload to ESP32"""

    def __init__(self, host='0.0.0.0', port=8888, timeout=30):
        """
        Initialize OTA Server

        Args:
            host (str): Server host address
            port (int): Server port
            timeout (int): Connection timeout in seconds
        """
        self.host = host
        self.port = port
        self.timeout = timeout
        self.server_socket = None
        self.client_socket = None

    def start(self):
        """Start the OTA server"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(1)
            self.server_socket.settimeout(self.timeout)

            print(f"[*] OTA Server started on {self.host}:{self.port}")
            print(f"[*] Waiting for ESP32 connection...")

        except Exception as e:
            print(f"[ERROR] Failed to start server: {e}")
            sys.exit(1)

    def wait_for_connection(self):
        """Wait for ESP32 to connect"""
        try:
            self.client_socket, addr = self.server_socket.accept()
            self.client_socket.settimeout(self.timeout)
            print(f"[+] ESP32 connected from {addr}")
            return True

        except socket.timeout:
            print(f"[ERROR] Connection timeout after {self.timeout} seconds")
            return False
        except Exception as e:
            print(f"[ERROR] Connection error: {e}")
            return False

    def send_firmware(self, firmware_path):
        """
        Send firmware file to ESP32

        Args:
            firmware_path (str): Path to firmware file

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Check if file exists
            if not os.path.exists(firmware_path):
                print(f"[ERROR] Firmware file not found: {firmware_path}")
                return False

            # Get file size
            file_size = os.path.getsize(firmware_path)
            print(f"[*] Firmware file size: {file_size} bytes")

            if file_size == 0:
                print(f"[ERROR] Firmware file is empty")
                return False

            # Send file size first (4 bytes, little-endian)
            size_bytes = file_size.to_bytes(4, byteorder='little')
            self.client_socket.sendall(size_bytes)
            print(f"[+] Sent firmware size: {file_size} bytes")

            # Wait for acknowledge
            ack = self.client_socket.recv(1)
            if ack != b'A':
                print(f"[ERROR] No acknowledge from ESP32")
                return False

            print(f"[+] ESP32 acknowledged")

            # Send firmware file in chunks
            chunk_size = 1024
            bytes_sent = 0

            with open(firmware_path, 'rb') as f:
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break

                    self.client_socket.sendall(chunk)
                    bytes_sent += len(chunk)

                    # Print progress
                    progress = (bytes_sent / file_size) * 100
                    print(f"\r[*] Sending: {bytes_sent}/{file_size} bytes ({progress:.1f}%)", end='', flush=True)

            print()  # New line after progress
            print(f"[+] Firmware sent successfully: {bytes_sent} bytes")

            # Wait for final acknowledge
            ack = self.client_socket.recv(1)
            if ack != b'D':
                print(f"[WARNING] Final acknowledge not received")
            else:
                print(f"[+] ESP32 confirmed firmware download")

            return True

        except Exception as e:
            print(f"[ERROR] Failed to send firmware: {e}")
            return False

    def close(self):
        """Close server connection"""
        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass

        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass

        print("[*] Server closed")


def main():
    parser = argparse.ArgumentParser(
        description='OTA Server for STM8 Firmware Upload via ESP32',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python ota_server.py firmware.bin
  python ota_server.py firmware.bin --host 192.168.1.100 --port 8888
  python ota_server.py firmware.bin --timeout 60
        '''
    )

    parser.add_argument('firmware', help='Path to firmware file to upload')
    parser.add_argument('--host', default='0.0.0.0', help='Server host address (default: 0.0.0.0)')
    parser.add_argument('--port', type=int, default=8888, help='Server port (default: 8888)')
    parser.add_argument('--timeout', type=int, default=30, help='Connection timeout in seconds (default: 30)')

    args = parser.parse_args()

    # Create and start server
    server = OTAServer(host=args.host, port=args.port, timeout=args.timeout)
    server.start()

    try:
        # Wait for ESP32 connection
        if not server.wait_for_connection():
            sys.exit(1)

        # Send firmware
        if server.send_firmware(args.firmware):
            print("[+] OTA upload completed successfully!")
            sys.exit(0)
        else:
            print("[ERROR] OTA upload failed")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n[*] Interrupted by user")
        sys.exit(1)
    finally:
        server.close()


if __name__ == '__main__':
    main()
