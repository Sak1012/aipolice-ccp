from __future__ import annotations

import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import get_api_token
from app.db.session import get_db
from app.models.api_token import ApiToken
from app.models.audit import AuditEvent
from app.schemas.enforce import EnforceRequest, EnforceResponse
from app.services.policy_engine import policy_engine

router = APIRouter()


def _handle_enforce(
    direction: str,
    payload: EnforceRequest,
    api_token: ApiToken,
    db: Session,
) -> EnforceResponse:
    scopes = api_token.scopes_json or []
    if scopes and "enforce" not in scopes:
        raise HTTPException(status_code=403, detail="Token missing enforce scope")
    start = time.perf_counter()
    decision, output_text, detections, matched_rules = policy_engine.evaluate(
        db, api_token.tenant_id, direction, payload.text
    )
    latency_ms = int((time.perf_counter() - start) * 1000)

    audit = AuditEvent(
        tenant_id=api_token.tenant_id,
        direction=direction,
        decision=decision,
        detections_json=detections,
        matched_rules_json=matched_rules,
        session_id=payload.context.session_id if payload.context else None,
        route=payload.context.route if payload.context else None,
        token_id=api_token.id,
        latency_ms=latency_ms,
        created_at=datetime.now(timezone.utc),
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)

    return EnforceResponse(
        decision=decision,
        text=output_text,
        detections=detections,
        matched_rules=matched_rules,
        audit_id=audit.id,
    )


@router.post("/input", response_model=EnforceResponse)
def enforce_input(
    payload: EnforceRequest,
    api_token: ApiToken = Depends(get_api_token),
    db: Session = Depends(get_db),
) -> EnforceResponse:
    return _handle_enforce("input", payload, api_token, db)


@router.post("/output", response_model=EnforceResponse)
def enforce_output(
    payload: EnforceRequest,
    api_token: ApiToken = Depends(get_api_token),
    db: Session = Depends(get_db),
) -> EnforceResponse:
    return _handle_enforce("output", payload, api_token, db)
