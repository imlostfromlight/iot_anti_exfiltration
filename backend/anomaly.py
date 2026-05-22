from datetime import datetime
from sqlalchemy.orm import Session
import models
from config import PACKET_RATE_THRESHOLD, PAYLOAD_SIZE_THRESHOLD, TRUSTED_PORTS


def check_network_anomaly(event: models.NetworkEvent, db: Session) -> list[dict]:
    alerts = []

    if event.packet_rate > PACKET_RATE_THRESHOLD:
        alerts.append({
            "alert_type": "PACKET_RATE_SPIKE",
            "severity": "HIGH" if event.packet_rate > PACKET_RATE_THRESHOLD * 3 else "MEDIUM",
            "description": f"Packet rate {event.packet_rate:.1f} pkt/s exceeds threshold {PACKET_RATE_THRESHOLD} pkt/s — possible data exfiltration",
        })

    if event.payload_size > PAYLOAD_SIZE_THRESHOLD:
        alerts.append({
            "alert_type": "LARGE_PAYLOAD",
            "severity": "HIGH" if event.payload_size > PAYLOAD_SIZE_THRESHOLD * 5 else "MEDIUM",
            "description": f"Payload size {event.payload_size} bytes exceeds threshold {PAYLOAD_SIZE_THRESHOLD} bytes",
        })

    if event.destination_port and event.destination_port not in TRUSTED_PORTS:
        alerts.append({
            "alert_type": "SUSPICIOUS_PORT",
            "severity": "MEDIUM",
            "description": f"Traffic on unusual port {event.destination_port} to {event.destination_ip}",
        })

    return alerts


def check_sensor_anomaly(reading: models.SensorReading) -> list[dict]:
    alerts = []
    # DHT22 operating range: -40 to 80°C, 0-100% RH
    if not (-40 <= reading.temperature <= 80):
        alerts.append({
            "alert_type": "SENSOR_OUT_OF_RANGE",
            "severity": "LOW",
            "description": f"Temperature {reading.temperature}°C outside DHT22 operating range — possible spoofed data",
        })
    if not (0 <= reading.humidity <= 100):
        alerts.append({
            "alert_type": "SENSOR_OUT_OF_RANGE",
            "severity": "LOW",
            "description": f"Humidity {reading.humidity}% outside valid range — possible spoofed data",
        })
    return alerts
