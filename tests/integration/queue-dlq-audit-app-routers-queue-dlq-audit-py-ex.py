# -*- coding: utf-8 -*-

import pytest
import requests
from app.routers.queue_dlq_audit import QueueDlqAuditRouter

def test_queue_dlq_audit_status_happy_path():
    url = "http://localhost:8000/api/queue-dlq-audit/status"
    response = requests.get(url)
    assert response.status_code == 200

def test_queue_dlq_audit_status_failure_path():
    url = "http://localhost:8000/api/queue-dlq-audit/fail"
    response = requests.get(url)
    assert response.status_code == 500
