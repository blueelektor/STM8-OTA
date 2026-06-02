"""
ESP32 MicroPython Script for STM8 Firmware Upload via OTA
Receives firmware from PC via WiFi and uploads to STM8 via UART

Configuration:
- UART: UART(1), pins: TX=GPIO17, RX=GPIO16, baudrate=115200
- STM8 Bootstrap: GPIO pins for controlling boot mode
- WiFi: Station mode

Behavior:
- Auto-starts on power-up
- Waits for OTA firmware upload
- Uploads to STM8 after receiving complete firmware
- Returns to waiting state for next upload
"""

import socket
import machine
import time
import network
from machine import UART, Pin
import os


class STM8OTAUploader:
    """Handle OTA firmware upload and STM8 programming"""

    # Configuration
    WIFI_SSID = "your_wifi_ssid"
    WIFI_PASSWORD = "your_wifi_password"
    OTA_SERVER_HOST = "192.168.1.100"  # PC IP address
    OTA_SERVER_PORT = 8888

    # UART Configuration
    UART_NUM = 1
    UART_TX = 17
    UART_RX = 16
    UART_BAUD = 115200

    # GPIO Configuration for STM8 Bootstrap
    STM8_BOOT_PIN = 25  # GPIO pin to control STM8 boot mode
    STM8_RESET_PIN = 26  # GPIO pin to control STM8 reset

    def __init__(self):
        """Initialize STM8 OTA Uploader"""
        self.uart = None
        self.firmware_buffer = bytearray()
        self.firmware_size = 0
        self.connected_to_wifi = False

        print("[*] STM8 OTA Uploader initializing...")
        self._init_uart()
        self._init_gpio()
        self._connect_wifi()

    def _init_uart(self):
        """Initialize UART for STM8 communication"""
        try:
            self.uart = UART(self.UART_NUM, self.UART_BAUD)
            self.uart.init(tx=self.UART_TX, rx=self.UART_RX, bits=8, parity=None, stop=1)
            print("[+] UART initialized: baudrate={}".format(self.UART_BAUD))
        except Exception as e:
            print("[ERROR] Failed to initialize UART: {}".format(e))

    def _init_gpio(self):
        """Initialize GPIO pins for STM8 control"""
        try:
            self.boot_pin = Pin(self.STM8_BOOT_PIN, Pin.OUT)
            self.reset_pin = Pin(self.STM8_RESET_PIN, Pin.OUT)

            # Set default state: normal mode (not boot mode)
            self.boot_pin.value(0)
            self.reset_pin.value(1)

            print("[+] GPIO initialized for STM8 control")
        except Exception as e:
            print("[ERROR] Failed to initialize GPIO: {}".format(e))

    def _connect_wifi(self):
        """Connect to WiFi network"""
        try:
            wlan = network.WLAN(network.STA_IF)
            wlan.active(True)

            if not wlan.isconnected():
                print("[*] Connecting to WiFi: {}...".format(self.WIFI_SSID))
                wlan.connect(self.WIFI_SSID, self.WIFI_PASSWORD)

                # Wait for connection
                timeout = 20
                while not wlan.isconnected() and timeout > 0:
                    time.sleep(0.5)
                    timeout -= 1

            if wlan.isconnected():
                config = wlan.ifconfig()
                print("[+] WiFi connected!")
                print("[*] IP: {}".format(config[0]))
                self.connected_to_wifi = True
            else:
                print("[ERROR] Failed to connect to WiFi")
                self.connected_to_wifi = False

        except Exception as e:
            print("[ERROR] WiFi connection error: {}".format(e))
            self.connected_to_wifi = False

    def wait_for_firmware(self):
        """Wait for firmware upload from PC"""
        try:
            print("[*] Waiting for firmware upload on port {}...".format(self.OTA_SERVER_PORT))

            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('0.0.0.0', self.OTA_SERVER_PORT))
            sock.listen(1)
            sock.settimeout(600)  # 10 minute timeout

            try:
                conn, addr = sock.accept()
                print("[+] Connection from PC: {}".format(addr))
                conn.settimeout(30)

                # Receive firmware size (4 bytes)
                size_data = conn.recv(4)
                if len(size_data) < 4:
                    print("[ERROR] Failed to receive firmware size")
                    conn.close()
                    sock.close()
                    return False

                self.firmware_size = int.from_bytes(size_data, byteorder='little')
                print("[*] Firmware size: {} bytes".format(self.firmware_size))

                # Send acknowledge
                conn.send(b'A')

                # Receive firmware data
                self.firmware_buffer = bytearray()
                bytes_received = 0

                while bytes_received < self.firmware_size:
                    chunk = conn.recv(1024)
                    if not chunk:
                        print("[ERROR] Connection closed unexpectedly")
                        conn.close()
                        sock.close()
                        return False

                    self.firmware_buffer.extend(chunk)
                    bytes_received += len(chunk)

                    # Print progress
                    progress = (bytes_received / self.firmware_size) * 100
                    print("\r[*] Received: {}/{} bytes ({:.1f}%)".format(
                        bytes_received, self.firmware_size, progress), end='')

                print()  # New line after progress
                print("[+] Firmware received successfully!")

                # Send final acknowledge
                conn.send(b'D')
                conn.close()
                sock.close()

                return True

            except socket.timeout:
                print("[ERROR] Connection timeout")
                sock.close()
                return False

        except Exception as e:
            print("[ERROR] Failed to receive firmware: {}".format(e))
            return False

    def enter_stm8_boot_mode(self):
        """Enter STM8 bootloader mode"""
        try:
            print("[*] Entering STM8 boot mode...")
            self.boot_pin.value(1)  # Set BOOT pin high
            time.sleep(0.1)
            self.reset_pin.value(0)  # Reset STM8
            time.sleep(0.1)
            self.reset_pin.value(1)  # Release reset
            time.sleep(0.5)
            print("[+] STM8 in boot mode")
        except Exception as e:
            print("[ERROR] Failed to enter boot mode: {}".format(e))

    def exit_stm8_boot_mode(self):
        """Exit STM8 bootloader mode (normal mode)"""
        try:
            print("[*] Exiting STM8 boot mode...")
            self.boot_pin.value(0)  # Set BOOT pin low
            time.sleep(0.1)
            self.reset_pin.value(0)  # Reset STM8
            time.sleep(0.1)
            self.reset_pin.value(1)  # Release reset
            time.sleep(0.5)
            print("[+] STM8 in normal mode")
        except Exception as e:
            print("[ERROR] Failed to exit boot mode: {}".format(e))

    def upload_to_stm8(self):
        """Upload firmware to STM8"""
        try:
            if self.firmware_size == 0:
                print("[ERROR] No firmware to upload")
                return False

            print("[*] Uploading firmware to STM8...")

            # Enter bootloader mode
            self.enter_stm8_boot_mode()

            # Send firmware via UART
            bytes_sent = 0
            chunk_size = 256

            while bytes_sent < len(self.firmware_buffer):
                chunk_end = min(bytes_sent + chunk_size, len(self.firmware_buffer))
                chunk = self.firmware_buffer[bytes_sent:chunk_end]

                self.uart.write(chunk)
                bytes_sent += len(chunk)

                # Print progress
                progress = (bytes_sent / len(self.firmware_buffer)) * 100
                print("\r[*] Uploading: {}/{} bytes ({:.1f}%)".format(
                    bytes_sent, len(self.firmware_buffer), progress), end='')

                time.sleep(0.01)  # Small delay between chunks

            print()  # New line after progress

            # Wait for STM8 response (if applicable)
            time.sleep(1)

            # Exit bootloader mode
            self.exit_stm8_boot_mode()

            print("[+] Firmware uploaded to STM8 successfully!")
            self.firmware_buffer = bytearray()
            self.firmware_size = 0

            return True

        except Exception as e:
            print("[ERROR] Failed to upload firmware: {}".format(e))
            return False

    def run(self):
        """Main loop: wait for firmware and upload"""
        print("[+] STM8 OTA Uploader ready!")
        print("[*] Waiting for firmware uploads...")

        while True:
            try:
                # Wait for firmware from PC
                if self.wait_for_firmware():
                    # Upload to STM8
                    self.upload_to_stm8()

                # Return to waiting state
                print("[*] Waiting for next firmware upload...")
                time.sleep(1)

            except KeyboardInterrupt:
                print("\n[*] Interrupted")
                break
            except Exception as e:
                print("[ERROR] Unexpected error: {}".format(e))
                time.sleep(5)


def main():
    """Main entry point"""
    try:
        uploader = STM8OTAUploader()
        uploader.run()
    except Exception as e:
        print("[FATAL ERROR] {}".format(e))
        machine.reset()


# Auto-start on power-up
if __name__ == '__main__':
    main()
