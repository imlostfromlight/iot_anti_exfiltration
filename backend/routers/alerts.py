from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from database import get_db
import models
import schemas

router = APIRouter()


@router.get("", response_model=list[schemas.AlertOut])
def get_alerts(
    resolved: bool | None = Query(None),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(models.Alert)
    if resolved is not None:
        q = q.filter(models.Alert.is_resolved == resolved)
    return q.order_by(desc(models.Alert.timestamp)).limit(limit).all()


@router.get("/count/unresolved")
def unresolved_count(db: Session = Depends(get_db)):
    count = db.query(models.Alert).filter_by(is_resolved=False).count()
    return {"count": count}


@router.patch("/{alert_id}/resolve", response_model=schemas.AlertOut)
def resolve_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(models.Alert).get(alert_id)
    if not alert:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_resolved = True
    db.commit()
    db.refresh(alert)
    return alert
