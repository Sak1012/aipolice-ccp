from __future__ import annotations

from typing import List, Tuple

from sqlalchemy.orm import Session

from app.models.policy import PolicyRule, PolicySet
from app.services.classifier import classifier
from app.services.redaction import redact_text


class PolicyEngine:
    def evaluate(
        self, db: Session, tenant_id: str, direction: str, text: str
    ) -> tuple[str, str, List[dict], List[dict]]:
        active_set = (
            db.query(PolicySet)
            .filter(PolicySet.tenant_id == tenant_id, PolicySet.is_active.is_(True))
            .first()
        )
        detections = classifier.run(text)
        detection_dicts = [
            {
                "type": detection.type,
                "start": detection.start,
                "end": detection.end,
                "confidence": detection.confidence,
                "evidence": detection.evidence,
            }
            for detection in detections
        ]
        if not active_set:
            return "ALLOW", text, detection_dicts, []

        rules = (
            db.query(PolicyRule)
            .filter(PolicyRule.policy_set_id == active_set.id)
            .all()
        )
        matched_rules: List[PolicyRule] = []
        for rule in rules:
            if rule.direction not in {direction, "both"}:
                continue
            match_types = set(rule.match_types_json or [])
            if any(det.type in match_types for det in detections):
                matched_rules.append(rule)

        decision = "ALLOW"
        if any(rule.action == "BLOCK" for rule in matched_rules):
            decision = "BLOCK"
        elif any(rule.action == "REDACT" for rule in matched_rules):
            decision = "REDACT"

        output_text = text
        if decision == "REDACT":
            output_text = redact_text(text, detections)
        if decision == "BLOCK":
            output_text = ""

        matched_rule_dicts = [
            {
                "id": rule.id,
                "name": rule.name,
                "direction": rule.direction,
                "match_types": rule.match_types_json,
                "action": rule.action,
                "severity": rule.severity,
            }
            for rule in matched_rules
        ]
        return decision, output_text, detection_dicts, matched_rule_dicts


policy_engine = PolicyEngine()
