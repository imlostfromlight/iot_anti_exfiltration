import json
import asyncio
import threading
from datetime import datetime
import paho.mqtt.client as mqtt
from sqlalchemy.orm import Session
import models
from database import SessionLocal
import anomaly

from config import MQTT_BROKER_HOST as BROKER_HOST, MQTT_BROKER_PORT as BROKER_PORT

# Topics:
#   iot/{device_id}/sensor   → {"temperature": 23.5, "humidity": 65.2}
#   iot/{device_id}/network  → {"packet_rate": 2.1, "payload_size": 48, "destination_ip": "x", "destination_port": 1883, "protocol": "MQTT"}
#   iot/{device_id}/register → {"name": "Sensor Node 1", "mac": "AA:BB:...", "ip": "192.168.1.x", "type": "sensor"}


class MQTTHandler:
    def __init__(self, broadcast_callback=None, loop=None):
        self.broadcast = broadcast_callback
        self.loop = loop
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def start(self):
        try:
            self.client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
            self.client.loop_start()
        except Exception as e:
            print(f"[MQTT] Could not connect to broker at {BROKER_HOST}:{BROKER_PORT} — {e}")
            print("[MQTT] Running without MQTT. Use the simulator endpoint instead.")

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            print(f"[MQTT] Connected to {BROKER_HOST}:{BROKER_PORT}")
            client.subscribe("iot/+/sensor")
            client.subscribe("iot/+/network")
            client.subscribe("iot/+/register")
            client.subscribe("iot/+/status")   # device acks quarantine commands
        else:
            print(f"[MQTT] Connection failed: {reason_code}")

    def _on_message(self, client, userdata, msg):
        try:
            parts = msg.topic.split("/")
            if len(parts) != 3:
                return
            _, device_id, topic_type = parts
            payload = json.loads(msg.payload.decode())
            self._handle(device_id, topic_type, payload)
        except Exception as e:
            print(f"[MQTT] Error processing message: {e}")

    def _handle(self, device_id: str, topic_type: str, payload: dict):
        db: Session = SessionLocal()
        try:
            self._ensure_device(db, device_id)
            ws_message = None

            if topic_type == "register":
                device = db.query(models.Device).filter_by(device_id=device_id).first()
                device.name = payload.get("name", device.name)
                device.mac_address = payload.get("mac", device.mac_address)
                device.ip_address = payload.get("ip", device.ip_address)
                device.device_type = payload.get("type", device.device_type)
                db.commit()
                ws_message = {"type": "device_update", "device_id": device_id}

            elif topic_type == "sensor":
                reading = models.SensorReading(
                    device_id=device_id,
                    temperature=payload["temperature"],
                    humidity=payload["humidity"],
                    timestamp=datetime.utcnow(),
                )
                db.add(reading)
                db_alerts = anomaly.check_sensor_anomaly(reading)
                self._save_alerts(db, device_id, db_alerts)
                db.commit()
                ws_message = {
                    "type": "sensor",
                    "device_id": device_id,
                    "temperature": payload["temperature"],
                    "humidity": payload["humidity"],
                    "timestamp": datetime.utcnow().isoformat(),
                }

            elif topic_type == "network":
                is_anomaly = (
                    payload.get("packet_rate", 0) > anomaly.PACKET_RATE_THRESHOLD
                    or payload.get("payload_size", 0) > anomaly.PAYLOAD_SIZE_THRESHOLD
                )
                event = models.NetworkEvent(
                    device_id=device_id,
                    packet_rate=payload.get("packet_rate", 0),
                    payload_size=payload.get("payload_size", 0),
                    destination_ip=payload.get("destination_ip", ""),
                    destination_port=payload.get("destination_port", 0),
                    protocol=payload.get("protocol", "MQTT"),
                    is_anomaly=is_anomaly,
                    timestamp=datetime.utcnow(),
                )
                db.add(event)
                db_alerts = anomaly.check_network_anomaly(event, db)
                self._save_alerts(db, device_id, db_alerts)
                db.commit()
                ws_message = {
                    "type": "network",
                    "device_id": device_id,
                    "packet_rate": event.packet_rate,
                    "is_anomaly": is_anomaly,
                    "timestamp": datetime.utcnow().isoformat(),
                }
                if db_alerts:
                    ws_message["alert"] = db_alerts[0]

            elif topic_type == "status":
                # Device acknowledged a command (e.g. {"status": "quarantined"})
                ws_message = {"type": "device_update", "device_id": device_id, "status": payload}

            if ws_message and self.broadcast and self.loop:
                asyncio.run_coroutine_threadsafe(self.broadcast(ws_message), self.loop)

        finally:
            db.close()

    def _ensure_device(self, db: Session, device_id: str):
        device = db.query(models.Device).filter_by(device_id=device_id).first()
        if not device:
            device = models.Device(device_id=device_id)
            db.add(device)
        device.last_seen = datetime.utcnow()
        db.commit()

    def quarantine_device(self, device_id: str):
        """Publish a stop command to the device and mark it quarantined in the DB."""
        payload = json.dumps({"action": "quarantine"})
        self.client.publish(f"iot/{device_id}/command", payload)
        print(f"[QUARANTINE] Command sent to {device_id}")

        db: Session = SessionLocal()
        try:
            device = db.query(models.Device).filter_by(device_id=device_id).first()
            if device:
                device.is_quarantined = True
                db.commit()
        finally:
            db.close()

    def release_device(self, device_id: str):
        """Lift quarantine — tell the device to resume normal operation."""
        payload = json.dumps({"action": "resume"})
        self.client.publish(f"iot/{device_id}/command", payload)
        print(f"[QUARANTINE] Released {device_id}")

        db: Session = SessionLocal()
        try:
            device = db.query(models.Device).filter_by(device_id=device_id).first()
            if device:
                device.is_quarantined = False
                db.commit()
        finally:
            db.close()

    def _save_alerts(self, db: Session, device_id: str, alerts: list[dict]):
        for a in alerts:
            db.add(models.Alert(device_id=device_id, **a))
        # Auto-quarantine on HIGH or CRITICAL severity
        if any(a["severity"] in ("HIGH", "CRITICAL") for a in alerts):
            self.quarantine_device(device_id)
