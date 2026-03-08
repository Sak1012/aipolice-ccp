from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String

from app.db.base import Base


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(String, primary_key=True, default=lambda: uuid4().hex)
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    direction = Column(String, nullable=False)
    decision = Column(String, nullable=False)
    detections_json = Column(JSON, nullable=False, default=list)
    matched_rules_json = Column(JSON, nullable=False, default=list)
    created_at = Column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    session_id = Column(String, nullable=True)
    route = Column(String, nullable=True)
    token_id = Column(String, nullable=True)
    latency_ms = Column(Integer, nullable=True)
