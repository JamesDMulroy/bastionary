import pytest
from app import bastionary
from scripts.bastionary import LoginFingerprint
import numpy as np

def test_suspicious_login_alerts():
    # happy-path test
    fingerprint = LoginFingerprint("192.168.0.1", "Mozilla/5.0", 1)
    event = bastionary.anomaly_detection_service.process(fingerprint)
    assert event.severity == 0

def test_invalid_ip():
    # failure-path test
    fingerprint = LoginFingerprint("10.0.0.1", "Mozilla/4.0", 1)
    event = bastionary.anomaly_detection_service.process(fingerprint)
    assert event.severity != 0
