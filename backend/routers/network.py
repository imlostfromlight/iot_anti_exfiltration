from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from database import get_db
import models
import schemas

router = APIRouter()


@router.get("/events", response_model=list[schemas.NetworkEventOut])
def get_events(
    device_id: str | None = Query(None),
    anomaly_only: bool = Query(False),
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(models.NetworkEvent)
    if device_id:
        q = q.filter(models.NetworkEvent.device_id == device_id)
    if anomaly_only:
        q = q.filter(models.NetworkEvent.is_anomaly == True)
    return q.order_by(desc(models.NetworkEvent.timestamp)).limit(limit).all()


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    from sqlalchemy import func
    total = db.query(func.count(models.NetworkEvent.id)).scalar()
    anomalies = db.query(func.count(models.NetworkEvent.id)).filter_by(is_anomaly=True).scalar()
    avg_rate = db.query(func.avg(models.NetworkEvent.packet_rate)).scalar() or 0
    return {
        "total_events": total,
        "anomaly_count": anomalies,
        "avg_packet_rate": round(avg_rate, 2),
    }
