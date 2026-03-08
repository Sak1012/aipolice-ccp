from __future__ import annotations

from typing import Iterable

from app.services.detectors.base import Detection

REDACTION_TEXT = "[REDACTED]"


def redact_text(text: str, detections: Iterable[Detection]) -> str:
    ordered = sorted(detections, key=lambda item: item.start)
    if not ordered:
        return text
    redacted_parts: list[str] = []
    last_index = 0
    for detection in ordered:
        if detection.start < last_index:
            continue
        redacted_parts.append(text[last_index : detection.start])
        redacted_parts.append(REDACTION_TEXT)
        last_index = detection.end
    redacted_parts.append(text[last_index:])
    return "".join(redacted_parts)
