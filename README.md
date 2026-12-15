# 🔐 IoT Anti-Exfiltration

Monitoring platform that detects **data exfiltration from IoT devices** (ESP32 sensors and cameras) by analysing network behaviour and sensor telemetry in real time.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![MQTT](https://img.shields.io/badge/MQTT-660066?logo=mqtt&logoColor=white)
![ESP32](https://img.shields.io/badge/ESP32-E7352C?logo=espressif&logoColor=white)

## How it works

```
ESP32 nodes (sensor / camera / monitor) ──MQTT──▶ Mosquitto (ACL-restricted)
                                                     │
                                          FastAPI backend (paho-mqtt)
                                          ├─ anomaly detection rules
                                          ├─ SQLAlchemy storage (devices, readings, events, alerts)
                                          └─ WebSocket broadcast ──▶ live dashboard
```

### Detection rules (`backend/anomaly.py`)

| Alert | Trigger |
|-------|---------|
| `PACKET_RATE_SPIKE` | Packet rate above threshold (HIGH at 3× threshold) |
| `LARGE_PAYLOAD` | Payload size above threshold (HIGH at 5× threshold) |
| `SUSPICIOUS_PORT` | Traffic to a port outside the trusted list |

Thresholds live in `backend/config.py`.

## Repository layout

| Path | Contents |
|------|----------|
| `backend/` | FastAPI app, routers (`sensors`, `devices`, `alerts`, `network`, `camera`), MQTT handler, simulator |
| `esp32/` | Firmware for `sensor_node`, `camera_node`, `monitor_node` |
| `mosquitto/` | Broker config with per-device ACLs |
| `frontend/` | Live dashboard |

## Quick start

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

Start an MQTT broker with the config in `mosquitto/`, then flash the ESP32 nodes (see `esp32/README.txt`) or use the built-in simulator. On Windows, `start_backend.bat` and `start_frontend.bat` do this for you.
