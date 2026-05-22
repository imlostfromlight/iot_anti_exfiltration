"""
Injects fake data into the DB so the dashboard works without physical hardware.
POST /api/simulate/normal  — normal sensor + network readings
POST /api/simulate/attack  — simulates a data exfiltration event
"""
import random
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
import models
import anomaly

router = APIRouter()

FAKE_DEVICES = [
    {"device_id": "esp32-sensor-01", "name": "Sensor Node 1", "mac": "AA:BB:CC:DD:EE:01",
     "ip": "192.168.1.101", "type": "sensor"},
    {"device_id": "esp32-cam-01", "name": "Camera Node 1", "mac": "AA:BB:CC:DD:EE:02",
     "ip": "192.168.1.102", "type": "camera"},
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


@router.post("/normal")
def simulate_normal(db: Session = Depends(get_db)):
    _ensure_devices(db)
    readings = []
    events = []

    for d in FAKE_DEVICES:
        if d["type"] == "sensor":
            reading = models.SensorReading(
                device_id=d["device_id"],
                temperature=round(random.uniform(18, 28), 1),
                humidity=round(random.uniform(40, 70), 1),
            )
            db.add(reading)
            readings.append(d["device_id"])

        event = models.NetworkEvent(
            device_id=d["device_id"],
            packet_rate=round(random.uniform(0.5, 2.5), 2),
            payload_size=random.randint(40, 80),
            destination_ip="192.168.1.1",
            destination_port=1883,
            protocol="MQTT",
            is_anomaly=False,
        )
        db.add(event)
        events.append(d["device_id"])

    db.commit()
    return {"injected": {"readings": readings, "network_events": events}}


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

    alerts_data = anomaly.check_network_anomaly(event, db)
    for a in alerts_data:
        db.add(models.Alert(device_id=device_id, **a))

    db.commit()
    return {
        "simulated": "exfiltration",
        "device_id": device_id,
        "packet_rate": packet_rate,
        "payload_size": payload_size,
        "alerts_generated": len(alerts_data),
    }
