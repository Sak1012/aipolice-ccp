from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import require_admin
from app.core.security import generate_api_token, hash_api_token
from app.db.session import get_db
from app.models.api_token import ApiToken
from app.models.user import User
from app.schemas.token import TokenCreate, TokenOut, TokenWithPlaintext

router = APIRouter()


@router.post("", response_model=TokenWithPlaintext)
def create_token(
    payload: TokenCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> TokenWithPlaintext:
    plaintext = generate_api_token()
    token = ApiToken(
        tenant_id=current_user.tenant_id,
        name=payload.name,
        token_hash=hash_api_token(plaintext),
        scopes_json=payload.scopes,
    )
    db.add(token)
    db.commit()
    db.refresh(token)
    return TokenWithPlaintext(
        id=token.id,
        tenant_id=token.tenant_id,
        name=token.name,
        scopes=token.scopes_json,
        token=plaintext,
        created_at=token.created_at,
    )


@router.get("", response_model=list[TokenOut])
def list_tokens(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> list[TokenOut]:
    return (
        db.query(ApiToken)
        .filter(ApiToken.tenant_id == current_user.tenant_id)
        .order_by(ApiToken.created_at.desc())
        .all()
    )


@router.post("/{token_id}/revoke", response_model=TokenOut)
def revoke_token(
    token_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> TokenOut:
    token = (
        db.query(ApiToken)
        .filter(ApiToken.id == token_id, ApiToken.tenant_id == current_user.tenant_id)
        .first()
    )
    if not token:
        raise HTTPException(status_code=404, detail="Token not found")
    token.revoked_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(token)
    return token
