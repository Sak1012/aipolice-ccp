from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import require_admin
from app.db.session import get_db
from app.models.policy import PolicyRule, PolicySet
from app.models.user import User
from app.schemas.policy import (
    PolicyRuleCreate,
    PolicyRuleOut,
    PolicyRuleUpdate,
    PolicySetCreate,
    PolicySetOut,
)

router = APIRouter()


@router.post("/sets", response_model=PolicySetOut)
def create_policy_set(
    payload: PolicySetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> PolicySetOut:
    active = (
        db.query(PolicySet)
        .filter(PolicySet.tenant_id == current_user.tenant_id, PolicySet.is_active.is_(True))
        .first()
    )
    version = active.version + 1 if active else 1
    policy_set = PolicySet(
        tenant_id=current_user.tenant_id,
        name=payload.name,
        is_active=False,
        version=version,
    )
    db.add(policy_set)
    db.commit()
    db.refresh(policy_set)

    if payload.clone_active and active:
        rules = db.query(PolicyRule).filter(PolicyRule.policy_set_id == active.id).all()
        for rule in rules:
            cloned = PolicyRule(
                policy_set_id=policy_set.id,
                name=rule.name,
                direction=rule.direction,
                match_types_json=rule.match_types_json,
                action=rule.action,
                severity=rule.severity,
                config_json=rule.config_json,
            )
            db.add(cloned)
        db.commit()

    return policy_set


@router.get("/sets", response_model=list[PolicySetOut])
def list_policy_sets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> list[PolicySetOut]:
    return (
        db.query(PolicySet)
        .filter(PolicySet.tenant_id == current_user.tenant_id)
        .order_by(PolicySet.created_at.desc())
        .all()
    )


@router.post("/sets/{policy_set_id}/activate", response_model=PolicySetOut)
def activate_policy_set(
    policy_set_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> PolicySetOut:
    policy_set = (
        db.query(PolicySet)
        .filter(PolicySet.id == policy_set_id, PolicySet.tenant_id == current_user.tenant_id)
        .first()
    )
    if not policy_set:
        raise HTTPException(status_code=404, detail="Policy set not found")
    db.query(PolicySet).filter(PolicySet.tenant_id == current_user.tenant_id).update(
        {PolicySet.is_active: False}
    )
    policy_set.is_active = True
    db.commit()
    db.refresh(policy_set)
    return policy_set


@router.post("/rules", response_model=PolicyRuleOut)
def create_policy_rule(
    payload: PolicyRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> PolicyRuleOut:
    policy_set = (
        db.query(PolicySet)
        .filter(PolicySet.id == payload.policy_set_id, PolicySet.tenant_id == current_user.tenant_id)
        .first()
    )
    if not policy_set:
        raise HTTPException(status_code=404, detail="Policy set not found")
    rule = PolicyRule(
        policy_set_id=payload.policy_set_id,
        name=payload.name,
        direction=payload.direction,
        match_types_json=payload.match_types,
        action=payload.action,
        severity=payload.severity,
        config_json=payload.config,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.get("/sets/{policy_set_id}/rules", response_model=list[PolicyRuleOut])
def list_policy_rules(
    policy_set_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> list[PolicyRuleOut]:
    policy_set = (
        db.query(PolicySet)
        .filter(PolicySet.id == policy_set_id, PolicySet.tenant_id == current_user.tenant_id)
        .first()
    )
    if not policy_set:
        raise HTTPException(status_code=404, detail="Policy set not found")
    return (
        db.query(PolicyRule)
        .filter(PolicyRule.policy_set_id == policy_set_id)
        .order_by(PolicyRule.created_at.asc())
        .all()
    )


@router.patch("/rules/{rule_id}", response_model=PolicyRuleOut)
def update_policy_rule(
    rule_id: str,
    payload: PolicyRuleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> PolicyRuleOut:
    rule = (
        db.query(PolicyRule)
        .join(PolicySet, PolicySet.id == PolicyRule.policy_set_id)
        .filter(PolicyRule.id == rule_id, PolicySet.tenant_id == current_user.tenant_id)
        .first()
    )
    if not rule:
        raise HTTPException(status_code=404, detail="Policy rule not found")
    update_data = payload.model_dump(exclude_unset=True)
    if "match_types" in update_data:
        rule.match_types_json = update_data.pop("match_types")
    if "config" in update_data:
        rule.config_json = update_data.pop("config")
    for key, value in update_data.items():
        setattr(rule, key, value)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/rules/{rule_id}")
def delete_policy_rule(
    rule_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> dict:
    rule = (
        db.query(PolicyRule)
        .join(PolicySet, PolicySet.id == PolicyRule.policy_set_id)
        .filter(PolicyRule.id == rule_id, PolicySet.tenant_id == current_user.tenant_id)
        .first()
    )
    if not rule:
        raise HTTPException(status_code=404, detail="Policy rule not found")
    db.delete(rule)
    db.commit()
    return {"status": "deleted"}
