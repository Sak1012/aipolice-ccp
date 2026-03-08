from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class TokenCreate(BaseModel):
    name: str
    scopes: list[str] = []


class TokenOut(BaseModel):
    id: str
    tenant_id: str
    name: str
    scopes_json: list[str]
    revoked_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenWithPlaintext(BaseModel):
    id: str
    tenant_id: str
    name: str
    scopes: list[str]
    token: str
    created_at: datetime
