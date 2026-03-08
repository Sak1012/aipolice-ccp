from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, JSON, String

from app.db.base import Base


class PolicySet(Base):
    __tablename__ = "policy_sets"

    id = Column(String, primary_key=True, default=lambda: uuid4().hex)
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    is_active = Column(Boolean, default=False, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class PolicyRule(Base):
    __tablename__ = "policy_rules"

    id = Column(String, primary_key=True, default=lambda: uuid4().hex)
    policy_set_id = Column(
        String, ForeignKey("policy_sets.id"), nullable=False, index=True
    )
    name = Column(String, nullable=False)
    direction = Column(String, nullable=False)
    match_types_json = Column(JSON, nullable=False, default=list)
    action = Column(String, nullable=False)
    severity = Column(String, nullable=False, default="medium")
    config_json = Column(JSON, nullable=True)
    created_at = Column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
