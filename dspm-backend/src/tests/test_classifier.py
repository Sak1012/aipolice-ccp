import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")

from app.services.classifier import classifier


def test_classifier_detects_common_types():
    text = "Contact me at jane@example.com or +1 (415) 555-1234. Card 4111 1111 1111 1111. Token sk-abcdef1234567890"
    detections = classifier.run(text)
    types = {d.type for d in detections}
    assert "EMAIL" in types
    assert "PHONE" in types
    assert "CREDIT_CARD" in types
    assert "SECRET" in types
