from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import require_admin
from app.core.security import get_password_hash
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserOut

router = APIRouter()


@router.post("", response_model=UserOut)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> UserOut:
    if payload.tenant_id != current_user.tenant_id:
        raise HTTPException(status_code=403, detail="Cross-tenant user creation blocked")
    existing = (
        db.query(User)
        .filter(User.tenant_id == payload.tenant_id, User.email == payload.email)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="User already exists")
    user = User(
        tenant_id=payload.tenant_id,
        email=payload.email,
        password_hash=get_password_hash(payload.password),
        is_admin=payload.is_admin,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> list[UserOut]:
    return (
        db.query(User)
        .filter(User.tenant_id == current_user.tenant_id)
        .order_by(User.created_at.desc())
        .all()
    )
