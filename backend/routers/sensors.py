from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from database import get_db
import models
import schemas

router = APIRouter()


@router.get("/latest", response_model=list[schemas.SensorReadingOut])
def get_latest_readings(db: Session = Depends(get_db)):
    subq = (
        db.query(models.SensorReading.device_id,
                 models.SensorReading.timestamp.label("max_ts"))
        .group_by(models.SensorReading.device_id)
        .subquery()
    )
    rows = (
        db.query(models.SensorReading)
        .join(subq, (models.SensorReading.device_id == subq.c.device_id) &
              (models.SensorReading.timestamp == subq.c.max_ts))
        .all()
    )
    return rows


@router.get("/history", response_model=list[schemas.SensorReadingOut])
def get_history(
    device_id: str = Query(...),
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.SensorReading)
        .filter(models.SensorReading.device_id == device_id)
        .order_by(desc(models.SensorReading.timestamp))
        .limit(limit)
        .all()
    )
