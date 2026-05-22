from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class DeviceOut(BaseModel):
    id: int
    device_id: str
    name: str
    mac_address: str
    ip_address: str
    device_type: str
    is_trusted: bool
    is_quarantined: bool
    last_seen: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class DeviceUpdate(BaseModel):
    name: Optional[str] = None
    is_trusted: Optional[bool] = None
    device_type: Optional[str] = None


class SensorReadingOut(BaseModel):
    id: int
    device_id: str
    temperature: float
    humidity: float
    timestamp: datetime

    model_config = {"from_attributes": True}


class NetworkEventOut(BaseModel):
    id: int
    device_id: str
    packet_rate: float
    payload_size: int
    destination_ip: str
    destination_port: int
    protocol: str
    is_anomaly: bool
    timestamp: datetime

    model_config = {"from_attributes": True}


class AlertOut(BaseModel):
    id: int
    device_id: str
    alert_type: str
    severity: str
    description: str
    is_resolved: bool
    timestamp: datetime

    model_config = {"from_attributes": True}
