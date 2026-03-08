from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    tenant_id: str
    email: EmailStr
    password: str
    is_admin: bool = False


class UserOut(BaseModel):
    id: str
    tenant_id: str
    email: EmailStr
    is_admin: bool
    created_at: datetime

    model_config = {"from_attributes": True}
