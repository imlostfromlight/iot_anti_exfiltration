from datetime import datetime
from sqlalchemy import Boolean, Column, Float, Integer, String, DateTime
from database import Base


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True)
    device_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, default="Unknown Device")
    mac_address = Column(String, default="")
    ip_address = Column(String, default="")
    device_type = Column(String, default="unknown")  # sensor, camera, unknown
    is_trusted = Column(Boolean, default=False)
    is_quarantined = Column(Boolean, default=False)
    last_seen = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True)
    device_id = Column(String, index=True, nullable=False)
    temperature = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)


class NetworkEvent(Base):
    __tablename__ = "network_events"

    id = Column(Integer, primary_key=True)
    device_id = Column(String, index=True, nullable=False)
    packet_rate = Column(Float, default=0)
    payload_size = Column(Integer, default=0)
    destination_ip = Column(String, default="")
    destination_port = Column(Integer, default=0)
    protocol = Column(String, default="MQTT")
    is_anomaly = Column(Boolean, default=False)
    timestamp = Column(DateTime, default=datetime.utcnow)


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True)
    device_id = Column(String, index=True, nullable=False)
    alert_type = Column(String, nullable=False)
    severity = Column(String, default="MEDIUM")  # LOW, MEDIUM, HIGH, CRITICAL
    description = Column(String, nullable=False)
    is_resolved = Column(Boolean, default=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
