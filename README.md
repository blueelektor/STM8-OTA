# STM8 OTA Firmware Uploader

ESP32를 통해 STM8 마이크로컨트롤러에 무선(OTA)으로 펌웨어를 업로드하는 시스템입니다.

## 📋 개요

이 프로젝트는 PC에서 WiFi를 통해 ESP32로 펌웨어를 전송하고, ESP32가 UART 통신을 통해 STM8에 펌웨어를 프로그래밍하는 완전한 OTA(Over-The-Air) 업데이트 솔루션입니다.

### 주요 특징

- 🌐 WiFi를 이용한 무선 펌웨어 업로드
- 🔄 자동 부팅 시작
- 📡 UART를 통한 STM8 직접 프로그래밍
- ⚡ 높은 속도 (115200 baud rate)
- 💾 대용량 펌웨어 지원
- ✅ 진행 상황 표시

---

## 🔧 하드웨어 구성

### 필요한 부품

- **ESP32 개발 보드**
- **STM8 마이크로컨트롤러**
- **USB-TTL 컨버터** (PC ↔ ESP32 연결용, 선택사항)

### 핀 연결 (Pinout)

#### ESP32 ↔ STM8 (UART 연결)

| ESP32 | STM8 | 설명 |
|-------|------|------|
| GPIO17 (TX) | RX | 데이터 송신 |
| GPIO16 (RX) | TX | 데이터 수신 |
| GND | GND | 그라운드 (공통) |

#### ESP32 ↔ STM8 (부트로더 제어)

| ESP32 | STM8 | 설명 |
|-------|------|------|
| GPIO25 | BOOT | 부트로더 모드 제어 |
| GPIO26 | RESET | 리셋 제어 |

### 권장 회로도

```
ESP32                 STM8
GPIO17 (TX) -------> RX
GPIO16 (RX) <------ TX
GPIO25 --------> BOOT
GPIO26 --------> RESET
GND ----------> GND
```

---

## 📦 파일 설명

### 1. `main.py` - ESP32 펌웨어 (MicroPython)

ESP32에 업로드되는 메인 펌웨어입니다. WiFi를 통해 PC에서 펌웨어를 받고 STM8에 프로그래밍합니다.

#### 주요 클래스: `STM8OTAUploader`

**설정 값 (Configuration)**

```python
WIFI_SSID = "your_wifi_ssid"              # WiFi SSID
WIFI_PASSWORD = "your_wifi_password"      # WiFi 비밀번호
OTA_SERVER_HOST = "192.168.1.100"         # PC IP 주소
OTA_SERVER_PORT = 8888                     # OTA 서버 포트

UART_NUM = 1                               # UART 번호
UART_TX = 17                               # 송신 GPIO
UART_RX = 16                               # 수신 GPIO
UART_BAUD = 115200                        # 통신 속도

STM8_BOOT_PIN = 25                         # 부트 모드 GPIO
STM8_RESET_PIN = 26                        # 리셋 GPIO
```

**주요 메서드**

| 메서드 | 설명 |
|--------|------|
| `_init_uart()` | UART 초기화 |
| `_init_gpio()` | GPIO 핀 초기화 |
| `_connect_wifi()` | WiFi 연결 |
| `wait_for_firmware()` | PC에서 펌웨어 수신 대기 |
| `enter_stm8_boot_mode()` | STM8 부트로더 모드 진입 |
| `exit_stm8_boot_mode()` | STM8 정상 모드 복귀 |
| `upload_to_stm8()` | STM8에 펌웨어 업로드 |
| `run()` | 메인 루프 |

**동작 흐름**

1. 부팅 시 UART, GPIO, WiFi 초기화
2. 포트 8888에서 PC 연결 대기
3. PC에서 펌웨어 수신
4. STM8 부트로더 모드 진입
5. UART를 통해 펌웨어 전송
6. STM8 정상 모드 복귀
7. 다음 업로드를 위해 대기 상태로 복귀

---

### 2. `ota_server.py` - OTA 서버 (Python 3, PC용)

PC에서 실행되는 OTA 서버입니다. ESP32로 펌웨어 파일을 전송합니다.

#### 주요 클래스: `OTAServer`

**생성자 매개변수**

```python
host='0.0.0.0'      # 서버 호스트 (기본값: 모든 인터페이스)
port=8888            # 서버 포트
timeout=30           # 연결 타임아웃 (초)
```

**주요 메서드**

| 메서드 | 설명 |
|--------|------|
| `start()` | OTA 서버 시작 |
| `wait_for_connection()` | ESP32 연결 대기 |
| `send_firmware(firmware_path)` | 펌웨어 파일 전송 |
| `close()` | 연결 종료 |

**동작 흐름**

1. 서버 시작 (포트 8888)
2. ESP32 연결 대기
3. 펌웨어 파일 크기 전송 (4바이트, little-endian)
4. ESP32로부터 승인(ACK) 수신
5. 1KB 청크 단위로 펌웨어 전송
6. 전송 완료 신호 대기

**프로토콜**

```
PC → ESP32: [파일크기(4바이트)]
ESP32 → PC: 'A' (승인)
PC → ESP32: [펌웨어 데이터]
ESP32 → PC: 'D' (다운로드 완료)
```

---

## 🚀 사용 방법

### 준비 단계

1. **ESP32에 `main.py` 업로드**
   - MicroPython 펌웨어 설치
   - 설정 값 변경 (WiFi SSID, 비밀번호, IP 주소)
   - `main.py` 업로드

2. **WiFi 연결 확인**
   - ESP32 시리얼 모니터에서 WiFi 연결 확인
   - IP 주소 기록

### PC에서 펌웨어 업로드

**1. 터미널/명령 프롬프트에서:**

```bash
python ota_server.py firmware.bin
```

**2. 옵션과 함께:**

```bash
# ESP32가 다른 포트에서 수신 중인 경우
python ota_server.py firmware.bin --port 9999

# 타임아웃 시간 설정 (기본 30초)
python ota_server.py firmware.bin --timeout 60

# 호스트와 포트 모두 지정
python ota_server.py firmware.bin --host 192.168.1.100 --port 8888
```

**3. 출력 예시:**

```
[*] OTA Server started on 0.0.0.0:8888
[*] Waiting for ESP32 connection...
[+] ESP32 connected from ('192.168.1.50', 12345)
[*] Firmware file size: 65536 bytes
[+] Sent firmware size: 65536 bytes
[+] ESP32 acknowledged
[*] Sending: 65536/65536 bytes (100.0%)
[+] Firmware sent successfully: 65536 bytes
[+] ESP32 confirmed firmware download
[+] OTA upload completed successfully!
```

---

## 📊 상세 동작 흐름

### 시간 시퀀스 (Timing Sequence)

```
PC                          ESP32                        STM8
|                            |                            |
| 서버 시작                   |                            |
|                            | 부팅                      |
|                            | ├─ UART 초기화            |
|                            | ├─ GPIO 초기화            |
|                            | └─ WiFi 연결 대기         |
|                            |←―― WiFi 연결 ――→          |
|                            | 포트 8888 수신 대기        |
|                            |                            |
| 펌웨어 파일 준비            |                            |
|―― TCP 연결 요청 ――→        |                            |
|                    ← 연결 승인 ―|                            |
|                                                         |
| 파일크기(4B) 전송 ――→         |                            |
|                        ← 'A' 승인 ―|                            |
|                                                         |
| 펌웨어 데이터(1KB×n) ――→      |                            |
|                        ← 수신 중 ―|                            |
|                        | 부트 모드 진입 ――→            |
|                        | (BOOT=1, RESET) ~~|          |
|                        |                 |~부트로더 시작~|
|                        | UART 송신 ――――――→|            |
|                        | (펌웨어 데이터)    |            |
|                        |                 |~프로그래밍중~|
| ← 'D' 완료 신호 ―    |                            |
|                        | 정상 모드 복귀 ――→|            |
|                        | (BOOT=0, RESET)  |          |
|                        |                 └― 실행 시작 ―┘
|                        | 포트 8888 수신 대기        |
```

---

## ⚙️ 설정 변경 가이드

### WiFi 설정 변경 (`main.py`)

```python
# 8-9번 줄 수정
WIFI_SSID = "YOUR_SSID"          # 사용 중인 WiFi 이름
WIFI_PASSWORD = "YOUR_PASSWORD"  # WiFi 비밀번호
```

### 네트워크 설정 변경 (`main.py`)

```python
# 10-11번 줄 수정
OTA_SERVER_HOST = "192.168.1.100"  # PC의 WiFi IP 주소
OTA_SERVER_PORT = 8888             # 포트 (변경 가능)
```

### UART 핀 변경 (`main.py`)

```python
# 14-17번 줄 수정
UART_NUM = 1              # UART 번호 (0 또는 1)
UART_TX = 17              # TX 핀 번호
UART_RX = 16              # RX 핀 번호
UART_BAUD = 115200        # 통신 속도
```

### GPIO 핀 변경 (`main.py`)

```python
# 20-21번 줄 수정
STM8_BOOT_PIN = 25   # 원하는 GPIO 번호
STM8_RESET_PIN = 26  # 원하는 GPIO 번호
```

---

## 🔍 문제 해결 (Troubleshooting)

### ESP32가 WiFi 연결을 못 함

**증상:** `[ERROR] Failed to connect to WiFi`

**해결 방법:**
1. WiFi SSID와 비밀번호 재확인
2. WiFi 2.4GHz 대역 사용 (ESP32는 5GHz 미지원)
3. ESP32와 라우터 거리 단축
4. 라우터 재부팅 시도

### ESP32 연결 타임아웃

**증상:** `[ERROR] Connection timeout after 30 seconds`

**해결 방법:**
1. ESP32가 WiFi에 연결되었는지 확인
2. PC IP 주소 올바른지 확인 (`ipconfig` 또는 `ifconfig` 명령)
3. 타임아웃 값 증가: `python ota_server.py firmware.bin --timeout 60`
4. 방화벽에서 포트 8888 허용 확인

### 펌웨어 업로드 중 연결 끊김

**증상:** `[ERROR] Connection closed unexpectedly`

**해결 방법:**
1. 펌웨어 파일 크기 확인
2. WiFi 신호 강도 확인
3. USB 케이블 연결 상태 확인
4. ESP32 메모리 부족 확인 (큰 펌웨어인 경우)

### STM8이 부팅되지 않음

**증상:** ESP32는 펌웨어를 보냈으나 STM8이 실행되지 않음

**해결 방법:**
1. GPIO25(BOOT)와 GPIO26(RESET) 핀 연결 재확인
2. STM8 리셋 회로 확인
3. UART 통신 확인 (Logic Analyzer 사용 권장)
4. 펌웨어 파일 무결성 확인

---

## 📝 로그 해석

### ESP32 (main.py) 로그

```
[*] STM8 OTA Uploader initializing...     # 시작
[+] UART initialized                      # UART 정상
[+] GPIO initialized for STM8 control     # GPIO 정상
[+] WiFi connected!                       # WiFi 연결 성공
[*] IP: 192.168.1.50                      # 할당받은 IP
[*] Waiting for firmware upload...        # 대기 중
[+] Connection from PC: ('192.168.1.100', 12345)  # PC 연결됨
[*] Received: 65536/65536 bytes (100.0%)  # 수신 완료
[+] Firmware received successfully!       # 수신 성공
[*] Entering STM8 boot mode...            # 부트 모드 진입
[+] STM8 in boot mode                     # 부트 모드 확인
[*] Uploading: 65536/65536 bytes (100.0%)  # 업로드 완료
[+] Firmware uploaded to STM8 successfully! # 업로드 성공
[*] Exiting STM8 boot mode...             # 정상 모드 복귀
[+] STM8 in normal mode                   # 정상 모드 확인
```

### PC (ota_server.py) 로그

```
[*] OTA Server started on 0.0.0.0:8888       # 서버 시작
[*] Waiting for ESP32 connection...          # 대기 중
[+] ESP32 connected from ('192.168.1.50', 12345)  # ESP32 연결됨
[*] Firmware file size: 65536 bytes          # 파일 크기
[+] Sent firmware size: 65536 bytes          # 크기 전송 완료
[+] ESP32 acknowledged                       # 승인 수신
[*] Sending: 65536/65536 bytes (100.0%)      # 전송 완료
[+] Firmware sent successfully: 65536 bytes  # 전송 성공
[+] ESP32 confirmed firmware download        # 완료 확인됨
[+] OTA upload completed successfully!       # 전체 성공
```

---

## 🔐 보안 고려사항

- 본 프로토콜은 기본적인 OTA용이며, 상용 제품에서는 추가 보안 필요
- 펌웨어 무결성 검증 추가 권장
- 암호화 전송 고려 (TLS/SSL)
- 인증 메커니즘 추가 권장

---

## 📚 참고 자료

- [MicroPython 공식 문서](https://docs.micropython.org/)
- [ESP32 GPIO 핀맵](https://randomnerdtutorials.com/esp32-pinout-reference-diagrams/)
- [STM8 부트로더 참고서](https://www.st.com/)
- Python Socket 프로그래밍: [Python 공식 문서](https://docs.python.org/3/library/socket.html)

---

## 📄 라이선스

이 프로젝트는 MIT 라이선스 하에 배포됩니다.

---

## 💬 기여 및 피드백

버그 보고, 기능 제안, 코드 개선 등 모든 피드백은 환영합니다!

**최종 업데이트:** 2026년 6월 2일
