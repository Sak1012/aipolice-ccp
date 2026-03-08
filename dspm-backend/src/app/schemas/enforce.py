from __future__ import annotations

from pydantic import BaseModel


class EnforceContext(BaseModel):
    tenant_id: str | None = None
    session_id: str | None = None
    route: str | None = None
    user_id: str | None = None


class EnforceRequest(BaseModel):
    text: str
    context: EnforceContext | None = None


class EnforceResponse(BaseModel):
    decision: str
    text: str
    detections: list[dict]
    matched_rules: list[dict]
    audit_id: str
