from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class PolicySetCreate(BaseModel):
    name: str
    clone_active: bool = False


class PolicySetOut(BaseModel):
    id: str
    tenant_id: str
    name: str
    is_active: bool
    version: int
    created_at: datetime

    model_config = {"from_attributes": True}


class PolicyRuleCreate(BaseModel):
    policy_set_id: str
    name: str
    direction: str
    match_types: list[str]
    action: str
    severity: str = "medium"
    config: dict | None = None


class PolicyRuleUpdate(BaseModel):
    name: str | None = None
    direction: str | None = None
    match_types: list[str] | None = None
    action: str | None = None
    severity: str | None = None
    config: dict | None = None


class PolicyRuleOut(BaseModel):
    id: str
    policy_set_id: str
    name: str
    direction: str
    match_types_json: list[str]
    action: str
    severity: str
    config_json: dict | None
    created_at: datetime

    model_config = {"from_attributes": True}
