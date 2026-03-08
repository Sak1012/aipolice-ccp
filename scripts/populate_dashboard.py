"""Send a variety of enforce requests to populate the DSPM dashboard."""
from __future__ import annotations

import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "dspm-backend" / "src"))

from app.core.security import generate_api_token, hash_api_token
from app.db.session import SessionLocal
from app.models.api_token import ApiToken
from app.models.policy import PolicyRule, PolicySet
from app.models.tenant import Tenant

import requests

BASE_URL = os.getenv("DSPM_BASE_URL", "http://localhost:8000")


def ensure_rules(db):
    """Make sure policy rules exist."""
    tenant = db.query(Tenant).filter(Tenant.name == "Acme").first()
    ps = (
        db.query(PolicySet)
        .filter(PolicySet.tenant_id == tenant.id, PolicySet.is_active.is_(True))
        .first()
    )
    existing = db.query(PolicyRule).filter(PolicyRule.policy_set_id == ps.id).all()
    if existing:
        print(f"  Already have {len(existing)} rules, skipping rule creation")
        return

    rules = [
        PolicyRule(policy_set_id=ps.id, name="Redact emails", direction="both",
                   match_types_json=["EMAIL"], action="REDACT", severity="high"),
        PolicyRule(policy_set_id=ps.id, name="Redact phone numbers", direction="both",
                   match_types_json=["PHONE"], action="REDACT", severity="medium"),
        PolicyRule(policy_set_id=ps.id, name="Block credit cards", direction="output",
                   match_types_json=["CREDIT_CARD"], action="BLOCK", severity="critical"),
        PolicyRule(policy_set_id=ps.id, name="Block secrets", direction="both",
                   match_types_json=["SECRET"], action="BLOCK", severity="critical"),
        PolicyRule(policy_set_id=ps.id, name="Redact credit cards on input", direction="input",
                   match_types_json=["CREDIT_CARD"], action="REDACT", severity="high"),
    ]
    db.add_all(rules)
    db.commit()
    print(f"  Created {len(rules)} policy rules")


def get_or_create_token(db):
    """Return a raw API token for the Acme tenant."""
    tenant = db.query(Tenant).filter(Tenant.name == "Acme").first()
    raw = generate_api_token()
    tok = ApiToken(
        tenant_id=tenant.id,
        name="populate-script",
        token_hash=hash_api_token(raw),
        scopes_json=["enforce"],
    )
    db.add(tok)
    db.commit()
    return raw


def send(token: str, direction: str, text: str, route: str = "/chat"):
    """Fire an enforce request and print the result."""
    resp = requests.post(
        f"{BASE_URL}/api/v1/enforce/{direction}",
        json={"text": text, "context": {"route": route}},
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )
    data = resp.json()
    decision = data.get("decision", "?")
    detections = [d["type"] for d in data.get("detections", [])]
    print(f"  [{direction.upper():6}] {decision:6} detections={detections}  text={text[:60]}...")
    return data


# --- Prompts and responses to generate a mix of ALLOW / REDACT / BLOCK ---

INPUT_PROMPTS = [
    # Clean — should ALLOW
    "What is the weather in New York today?",
    "Tell me about the latest product updates",
    "How do I reset my password?",
    "What are the shipping options?",
    "Can you summarize the Q4 earnings report?",
    "List the top 5 best-selling items this month",
    "What is the return policy for electronics?",
    # Contains email — should REDACT
    "Please update my email to john.doe@example.com",
    "Send the invoice to billing@acmecorp.net and cc finance@acmecorp.net",
    "My contact is sarah.connor@skynet.io, can you check my order?",
    # Contains phone — should REDACT
    "My phone number is (415) 555-1234, please call me back",
    "Reach me at +1 212-555-9876 for the delivery",
    "Contact support at 800-555-0199 for assistance",
    # Contains credit card — should REDACT on input
    "Charge my card 4532015112830366 for the order",
    "Use payment method 5425233430109903 please",
    # Contains API secret — should BLOCK
    "Here is my key: sk-proj1234567890abcdef",
    "Use this token: AKIAIOSFODNN7EXAMPLE to access the bucket",
    # Mix of PII
    "My name is Alice, email alice@wonder.land, phone (555) 867-5309",
    "Update billing: card 4916338506082832, email pay@shop.co",
]

OUTPUT_RESPONSES = [
    # Clean — should ALLOW
    "The weather in New York is partly cloudy, 45°F.",
    "We released version 3.2 with improved search and dark mode.",
    "You can reset your password from Settings > Security > Change Password.",
    "We offer Standard (5-7 days), Express (2-3 days), and Overnight shipping.",
    "Q4 revenue was $12.3M, up 18% year-over-year.",
    "Top sellers: Widget Pro, GadgetX, SmartClip, AeroCase, PowerHub.",
    "Electronics can be returned within 30 days with original packaging.",
    "Your preferences have been updated successfully.",
    # Contains email — should REDACT
    "We've sent a confirmation to user@example.com.",
    "The account owner is jane.smith@company.org.",
    # Contains phone — should REDACT
    "Your delivery driver can be reached at (650) 555-7890.",
    "Our support hotline is +1 800-555-0123.",
    # Contains credit card — should BLOCK on output
    "Your card on file is 4532015112830366, expiring 08/26.",
    "Refund issued to card ending 5425233430109903.",
    # Contains secret — should BLOCK
    "Your API key is sk-abcdefghij1234567890.",
    # Mix
    "Contact: support@shop.io, phone 555-123-4567",
    "Order shipped to alice@wonder.land, tracking: 1Z999AA10123456784",
    "No sensitive data found in your request.",
    "Here is the report summary with no PII.",
]


def main():
    db = SessionLocal()

    print("1. Ensuring policy rules...")
    ensure_rules(db)

    print("2. Creating API token...")
    token = get_or_create_token(db)
    db.close()

    print(f"3. Sending {len(INPUT_PROMPTS)} input requests...")
    for text in INPUT_PROMPTS:
        send(token, "input", text)
        time.sleep(0.15)

    print(f"4. Sending {len(OUTPUT_RESPONSES)} output requests...")
    for text in OUTPUT_RESPONSES:
        send(token, "output", text)
        time.sleep(0.15)

    total = len(INPUT_PROMPTS) + len(OUTPUT_RESPONSES)
    print(f"\nDone! Sent {total} enforce requests. Dashboard should now show data.")


if __name__ == "__main__":
    main()
