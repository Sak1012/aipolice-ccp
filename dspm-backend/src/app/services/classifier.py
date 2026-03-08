from __future__ import annotations

from typing import Iterable, List

from app.services.detectors.base import Detection
from app.services.detectors.regex import RegexDetector


class Classifier:
    def __init__(self) -> None:
        self.detectors = [RegexDetector()]

    def run(self, text: str) -> List[Detection]:
        detections: List[Detection] = []
        for detector in self.detectors:
            detections.extend(list(detector.detect(text)))
        return detections


classifier = Classifier()
