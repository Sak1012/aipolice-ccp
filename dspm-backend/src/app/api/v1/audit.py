from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.v1.deps import require_admin
from app.db.session import get_db
from app.models.audit import AuditEvent
from app.models.user import User
from app.schemas.audit import AuditEventOut

router = APIRouter()


@router.get("/events", response_model=list[AuditEventOut])
def list_audit_events(
    from_ts: Optional[datetime] = Query(None, alias="from"),
    to_ts: Optional[datetime] = Query(None, alias="to"),
    decision: Optional[str] = None,
    type: Optional[str] = None,  # noqa: A002
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> list[AuditEventOut]:
    query = db.query(AuditEvent).filter(AuditEvent.tenant_id == current_user.tenant_id)
    if from_ts:
        query = query.filter(AuditEvent.created_at >= from_ts)
    if to_ts:
        query = query.filter(AuditEvent.created_at <= to_ts)
    if decision:
        query = query.filter(AuditEvent.decision == decision)
    events = query.order_by(AuditEvent.created_at.desc()).all()

    if type:
        filtered = []
        for event in events:
            if any(det.get("type") == type for det in (event.detections_json or [])):
                filtered.append(event)
        return filtered
    return events


@router.get("/events/{event_id}", response_model=AuditEventOut)
def get_audit_event(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> AuditEventOut:
    event = (
        db.query(AuditEvent)
        .filter(AuditEvent.id == event_id, AuditEvent.tenant_id == current_user.tenant_id)
        .first()
    )
    if not event:
        raise HTTPException(status_code=404, detail="Audit event not found")
    return event
