# -*- coding: utf-8 -*-

import pytest
import logging
import app.audit

def test_audit_logging_happy_path():
    logger = logging.getLogger("app.audit")
    logger.setLevel(logging.DEBUG)
    assert logger.level == logging.DEBUG
    with app.audit.log_activity("Test activity"):
        assert logger.handlers[0].getEffectiveLevel() == logging.DEBUG

def test_audit_logging_failure_path():
    logger = logging.getLogger("app.audit")
    logger.setLevel(logging.ERROR)
    with pytest.raises(logging.LogRecord):
        with app.audit.log_activity("Test activity"):
            raise Exception("Test exception")
