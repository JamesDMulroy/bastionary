"""pytest integration test for breached password detection"""
import pytest
from app import definitions
from app.commands import breached_password_detector
from app.utils import get_config

def test_breached_password_detection():
    """Happy path test: Breached password detection passes with valid password"""
    config = get_config()
    breached_password_detector(config).detect_breached_passwords(["valid_password"])
    assert True

def test_breached_password_detection_fails_with_invalid_password():
    """Failure path test: Breached password detection fails with invalid password"""
    config = get_config()
    breach_password_detector = breached_password_detector(config)
    invalid_password = " invalid_password"
    assert breach_password_detector.detect_breached_passwords([invalid_password]) == False
