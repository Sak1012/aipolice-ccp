from __future__ import annotations

import re
from typing import Iterable

from app.services.detectors.base import Detection, Detector

EMAIL_REGEX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_REGEX = re.compile(
    r"(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)|\d{2,4})[\s.-]?\d{3}[\s.-]?\d{4}"
)
CREDIT_CARD_REGEX = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
SECRET_REGEX = re.compile(
    r"(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|Bearer\s+[A-Za-z0-9\-\._~\+\/=]+)",
    re.IGNORECASE,
)


def _luhn_check(number: str) -> bool:
    digits = [int(c) for c in number if c.isdigit()]
    if len(digits) < 13:
        return False
    checksum = 0
    parity = len(digits) % 2
    for idx, digit in enumerate(digits):
        if idx % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


class RegexDetector(Detector):
    def detect(self, text: str) -> Iterable[Detection]:
        for match in EMAIL_REGEX.finditer(text):
            yield Detection(
                type="EMAIL",
                start=match.start(),
                end=match.end(),
                confidence=0.9,
                evidence=match.group(0),
            )
        for match in PHONE_REGEX.finditer(text):
            yield Detection(
                type="PHONE",
                start=match.start(),
                end=match.end(),
                confidence=0.7,
                evidence=match.group(0),
            )
        for match in CREDIT_CARD_REGEX.finditer(text):
            raw = match.group(0)
            if _luhn_check(raw):
                yield Detection(
                    type="CREDIT_CARD",
                    start=match.start(),
                    end=match.end(),
                    confidence=0.8,
                    evidence=raw,
                )
        for match in SECRET_REGEX.finditer(text):
            yield Detection(
                type="SECRET",
                start=match.start(),
                end=match.end(),
                confidence=0.95,
                evidence=match.group(0),
            )
