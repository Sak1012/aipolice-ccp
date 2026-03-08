from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class AuditEventOut(BaseModel):
    id: str
    tenant_id: str
    direction: str
    decision: str
    detections_json: list[dict]
    matched_rules_json: list[dict]
    created_at: datetime
    session_id: str | None
    route: str | None
    token_id: str | None
    latency_ms: int | None

    model_config = {"from_attributes": True}
