from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass
class Detection:
    type: str
    start: int
    end: int
    confidence: float
    evidence: str


class Detector:
    def detect(self, text: str) -> Iterable[Detection]:
        raise NotImplementedError
