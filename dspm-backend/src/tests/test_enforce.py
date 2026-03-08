import os
import pathlib

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("SECRET_KEY", "test-secret")

from fastapi.testclient import TestClient

from app.core.security import generate_api_token, hash_api_token
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.main import app
from app.models.api_token import ApiToken
from app.models.policy import PolicyRule, PolicySet
from app.models.tenant import Tenant
from app.models.user import User
from app.core.security import get_password_hash


client = TestClient(app)


def setup_module():
    db_path = pathlib.Path("test.db")
    if db_path.exists():
        db_path.unlink()
    Base.metadata.create_all(bind=engine)


def test_enforce_redacts_email():
    db = SessionLocal()
    tenant = Tenant(name="Acme")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    user = User(
        tenant_id=tenant.id,
        email="admin@acme.com",
        password_hash=get_password_hash("password"),
        is_admin=True,
    )
    db.add(user)
    db.commit()

    policy_set = PolicySet(
        tenant_id=tenant.id,
        name="Default",
        is_active=True,
        version=1,
    )
    db.add(policy_set)
    db.commit()
    db.refresh(policy_set)

    rule = PolicyRule(
        policy_set_id=policy_set.id,
        name="Redact email",
        direction="input",
        match_types_json=["EMAIL"],
        action="REDACT",
        severity="high",
    )
    db.add(rule)
    db.commit()

    plaintext = generate_api_token()
    api_token = ApiToken(
        tenant_id=tenant.id,
        name="service",
        token_hash=hash_api_token(plaintext),
        scopes_json=["enforce"],
    )
    db.add(api_token)
    db.commit()

    response = client.post(
        "/api/v1/enforce/input",
        json={"text": "email me at jane@example.com"},
        headers={"Authorization": f"Bearer {plaintext}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "REDACT"
    assert "***REDACTED***" in body["text"]
    db.close()
