"""
ESP32-CAM integration.

The camera registers itself via MQTT (iot/{device_id}/register with type=camera).
The frontend fetches the stream URL from here and embeds it directly in an <img> tag.

ESP32-CAM streams MJPEG at: http://{camera_ip}/stream
Still image at:             http://{camera_ip}/capture
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
import models

router = APIRouter()


@router.get("")
def get_cameras(db: Session = Depends(get_db)):
    cameras = db.query(models.Device).filter_by(device_type="camera").all()
    return [
        {
            "device_id": c.device_id,
            "name": c.name,
            "ip_address": c.ip_address,
            "is_trusted": c.is_trusted,
            "last_seen": c.last_seen,
            # Frontend uses these URLs directly — no proxy needed
            "stream_url": f"http://{c.ip_address}/stream" if c.ip_address else None,
            "snapshot_url": f"http://{c.ip_address}/capture" if c.ip_address else None,
        }
        for c in cameras
    ]


@router.get("/{device_id}/snapshot-url")
def get_snapshot_url(device_id: str, db: Session = Depends(get_db)):
    cam = db.query(models.Device).filter_by(device_id=device_id, device_type="camera").first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    if not cam.ip_address:
        raise HTTPException(status_code=503, detail="Camera IP not registered yet")
    return {"snapshot_url": f"http://{cam.ip_address}/capture"}
