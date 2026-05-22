from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from database import get_db
import models
import schemas

router = APIRouter()


@router.get("", response_model=list[schemas.DeviceOut])
def get_devices(db: Session = Depends(get_db)):
    return db.query(models.Device).order_by(models.Device.last_seen.desc()).all()


@router.patch("/{device_id}", response_model=schemas.DeviceOut)
def update_device(device_id: str, update: schemas.DeviceUpdate, db: Session = Depends(get_db)):
    device = db.query(models.Device).filter_by(device_id=device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    for field, value in update.model_dump(exclude_none=True).items():
        setattr(device, field, value)
    db.commit()
    db.refresh(device)
    return device


@router.delete("/{device_id}")
def delete_device(device_id: str, db: Session = Depends(get_db)):
    device = db.query(models.Device).filter_by(device_id=device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    db.delete(device)
    db.commit()
    return {"ok": True}


@router.post("/{device_id}/quarantine", response_model=schemas.DeviceOut)
def quarantine_device(device_id: str, request: Request, db: Session = Depends(get_db)):
    device = db.query(models.Device).filter_by(device_id=device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    # Access the shared MQTTHandler from app state
    mqtt_handler = request.app.state.mqtt_handler
    if mqtt_handler:
        mqtt_handler.quarantine_device(device_id)
    else:
        device.is_quarantined = True
        db.commit()
    db.refresh(device)
    return device


@router.post("/{device_id}/release", response_model=schemas.DeviceOut)
def release_device(device_id: str, request: Request, db: Session = Depends(get_db)):
    device = db.query(models.Device).filter_by(device_id=device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    mqtt_handler = request.app.state.mqtt_handler
    if mqtt_handler:
        mqtt_handler.release_device(device_id)
    else:
        device.is_quarantined = False
        db.commit()
    db.refresh(device)
    return device
