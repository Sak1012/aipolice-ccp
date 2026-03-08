from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "dspm-backend" / "src"))

from app.core.security import generate_api_token, get_password_hash, hash_api_token
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.api_token import ApiToken
from app.models.policy import PolicyRule, PolicySet
from app.models.tenant import Tenant
from app.models.user import User


def main() -> None:
    tenant_name = os.getenv("SEED_TENANT_NAME", "Acme")
    admin_email = os.getenv("SEED_ADMIN_EMAIL", "admin@acme.com")
    admin_password = os.getenv("SEED_ADMIN_PASSWORD", "admin123")

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    tenant = db.query(Tenant).filter(Tenant.name == tenant_name).first()
    if not tenant:
        tenant = Tenant(name=tenant_name)
        db.add(tenant)
        db.commit()
        db.refresh(tenant)

    user = (
        db.query(User)
        .filter(User.tenant_id == tenant.id, User.email == admin_email)
        .first()
    )
    if not user:
        user = User(
            tenant_id=tenant.id,
            email=admin_email,
            password_hash=get_password_hash(admin_password),
            is_admin=True,
        )
        db.add(user)
        db.commit()

    policy_set = (
        db.query(PolicySet)
        .filter(PolicySet.tenant_id == tenant.id, PolicySet.is_active.is_(True))
        .first()
    )
    if not policy_set:
        policy_set = PolicySet(
            tenant_id=tenant.id,
            name="Default",
            is_active=True,
            version=1,
        )
        db.add(policy_set)
        db.commit()
        db.refresh(policy_set)

    existing_rules = (
        db.query(PolicyRule)
        .filter(PolicyRule.policy_set_id == policy_set.id)
        .all()
    )
    if not existing_rules:
        db.add_all(
            [
                PolicyRule(
                    policy_set_id=policy_set.id,
                    name="Redact emails",
                    direction="input",
                    match_types_json=["EMAIL"],
                    action="REDACT",
                    severity="high",
                ),
                PolicyRule(
                    policy_set_id=policy_set.id,
                    name="Block secrets",
                    direction="output",
                    match_types_json=["SECRET"],
                    action="BLOCK",
                    severity="critical",
                ),
            ]
        )
        db.commit()

    plaintext = generate_api_token()
    api_token = ApiToken(
        tenant_id=tenant.id,
        name="demo-token",
        token_hash=hash_api_token(plaintext),
        scopes_json=["enforce"],
    )
    db.add(api_token)
    db.commit()

    print("Seed complete")
    print(f"Tenant ID: {tenant.id}")
    print(f"Admin email: {admin_email}")
    print(f"Admin password: {admin_password}")
    print(f"API token: {plaintext}")


if __name__ == "__main__":
    main()
