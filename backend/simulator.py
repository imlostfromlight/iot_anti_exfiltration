"""
Injects fake data so the dashboard works without physical hardware.
"""
import random
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
import models
import anomaly

router = APIRouter()

FAKE_DEVICES = [
    {"device_id": "esp32-sensor-01", "name": "Sensor Node 1",
     "mac": "AA:BB:CC:DD:EE:01", "ip": "192.168.1.101", "type": "sensor"},
    {"device_id": "esp32-sensor-02", "name": "Sensor Node 2",
     "mac": "AA:BB:CC:DD:EE:03", "ip": "192.168.1.103", "type": "sensor"},
    {"device_id": "esp32-monitor-01", "name": "Monitor Node 1",
     "mac": "AA:BB:CC:DD:EE:04", "ip": "192.168.1.104", "type": "monitor"},
    {"device_id": "esp32-cam-01", "name": "Camera Node 1",
     "mac": "AA:BB:CC:DD:EE:02", "ip": "192.168.1.102", "type": "camera"},
]


def _ensure_devices(db: Session):
    for d in FAKE_DEVICES:
        existing = db.query(models.Device).filter_by(device_id=d["device_id"]).first()
        if not existing:
            db.add(models.Device(
                device_id=d["device_id"], name=d["name"],
                mac_address=d["mac"], ip_address=d["ip"],
                device_type=d["type"], is_trusted=True,
            ))
        else:
            existing.last_seen = datetime.utcnow()
    db.commit()


# ── Normal readings ────────────────────────────────────────────────────────────

@router.post("/normal")
def simulate_normal(db: Session = Depends(get_db)):
    _ensure_devices(db)
    for d in FAKE_DEVICES:
        if d["type"] == "sensor":
            db.add(models.SensorReading(
                device_id=d["device_id"],
                temperature=round(random.uniform(18, 28), 1),
                humidity=round(random.uniform(40, 70), 1),
            ))
        db.add(models.NetworkEvent(
            device_id=d["device_id"],
            packet_rate=round(random.uniform(0.5, 2.5), 2),
            payload_size=random.randint(40, 80),
            destination_ip="192.168.1.1",
            destination_port=1883,
            protocol="MQTT",
            is_anomaly=False,
        ))
    db.commit()
    return {"ok": True, "injected": "normal readings for all devices"}


# ── Attack / exfiltration ──────────────────────────────────────────────────────

@router.post("/attack")
def simulate_attack(db: Session = Depends(get_db)):
    _ensure_devices(db)
    device_id = "esp32-sensor-01"
    packet_rate = round(random.uniform(45, 120), 2)
    payload_size = random.randint(4000, 12000)

    event = models.NetworkEvent(
        device_id=device_id,
        packet_rate=packet_rate,
        payload_size=payload_size,
        destination_ip="203.0.113.42",
        destination_port=4444,
        protocol="TCP",
        is_anomaly=True,
    )
    db.add(event)
    for a in anomaly.check_network_anomaly(event, db):
        db.add(models.Alert(device_id=device_id, **a))
    db.commit()
    return {"ok": True, "packet_rate": packet_rate, "payload_size": payload_size}


# ── Devices mock ───────────────────────────────────────────────────────────────

@router.post("/devices")
def simulate_devices(db: Session = Depends(get_db)):
    """Register all fake devices so the Devices page has entries."""
    _ensure_devices(db)
    # Also add an unknown untrusted device to make it interesting
    unknown_id = "unknown-device-99"
    existing = db.query(models.Device).filter_by(device_id=unknown_id).first()
    if not existing:
        db.add(models.Device(
            device_id=unknown_id,
            name="Unknown Device",
            mac_address="FF:FF:FF:FF:FF:99",
            ip_address="192.168.1.199",
            device_type="unknown",
            is_trusted=False,
        ))
        db.commit()
    count = db.query(models.Device).count()
    return {"ok": True, "total_devices": count}


# ── Network history ────────────────────────────────────────────────────────────

@router.post("/network")
def simulate_network(db: Session = Depends(get_db)):
    """Inject 20 network events spread over the last 2 minutes."""
    _ensure_devices(db)
    now = datetime.utcnow()
    injected = 0
    for i in range(20):
        device = random.choice(FAKE_DEVICES)
        is_spike = random.random() < 0.15  # 15% chance of anomaly
        rate = round(random.uniform(40, 90), 2) if is_spike else round(random.uniform(0.5, 3), 2)
        size = random.randint(3000, 8000) if is_spike else random.randint(40, 80)
        db.add(models.NetworkEvent(
            device_id=device["device_id"],
            packet_rate=rate,
            payload_size=size,
            destination_ip="203.0.113.42" if is_spike else "192.168.1.1",
            destination_port=4444 if is_spike else 1883,
            protocol="TCP" if is_spike else "MQTT",
            is_anomaly=is_spike,
            timestamp=now - timedelta(seconds=(20 - i) * 6),
        ))
        injected += 1
    db.commit()
    return {"ok": True, "events_injected": injected}


# ── Alerts mock ────────────────────────────────────────────────────────────────

@router.post("/alerts")
def simulate_alerts(db: Session = Depends(get_db)):
    """Inject a mix of unresolved alerts at different severities."""
    _ensure_devices(db)
    samples = [
        ("esp32-sensor-01", "PACKET_RATE_SPIKE",  "HIGH",     "Packet rate 87.3 pkt/s exceeds threshold 15 pkt/s — possible data exfiltration"),
        ("esp32-sensor-01", "LARGE_PAYLOAD",       "HIGH",     "Payload size 9240 bytes exceeds threshold 800 bytes"),
        ("esp32-sensor-01", "SUSPICIOUS_PORT",     "MEDIUM",   "Traffic on unusual port 4444 to 203.0.113.42"),
        ("esp32-cam-01",    "PACKET_RATE_SPIKE",   "MEDIUM",   "Packet rate 22.1 pkt/s exceeds threshold 15 pkt/s"),
        ("unknown-device-99","SUSPICIOUS_PORT",    "CRITICAL", "Unknown device transmitting on port 6666 to 198.51.100.7"),
        ("esp32-sensor-02", "SENSOR_OUT_OF_RANGE", "LOW",      "Temperature 95.2°C outside DHT22 operating range — possible spoofed data"),
    ]
    for device_id, alert_type, severity, description in samples:
        db.add(models.Alert(
            device_id=device_id,
            alert_type=alert_type,
            severity=severity,
            description=description,
            is_resolved=False,
        ))
    db.commit()
    return {"ok": True, "alerts_injected": len(samples)}


# ── Reset everything ───────────────────────────────────────────────────────────

@router.post("/reset")
def reset_all(db: Session = Depends(get_db)):
    """Wipe all data. Useful for a clean demo."""
    db.query(models.Alert).delete()
    db.query(models.NetworkEvent).delete()
    db.query(models.SensorReading).delete()
    db.query(models.Device).delete()
    db.commit()
    return {"ok": True, "message": "All data cleared"}
