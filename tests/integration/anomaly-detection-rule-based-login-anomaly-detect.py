# -*- coding: utf-8

import pytest
import numpy as np
from scipy import stats
from app.main import create_app

class FakeRequest:
    def __init__(self, ip, device, fingerprint):
        self.ip = ip
        self.device = device
        self.fingerprint = fingerprint

def test_anomaly_detection_happy_path():
    app = create_app()
    req = FakeRequest('192.168.0.1', 'Laptop', '123456')
    req2 = FakeRequest('192.168.0.1', 'Laptop', '123456')
    assert not app.anomaly_detection(req)
    app.session.set_user(req)
    assert app.anomaly_detection(req2)

def test_anomaly_detection_brute_force():
    app = create_app()
    req = FakeRequest('192.168.0.1', 'Laptop', '123456')
    app.session.set_user(req)
    app.session.set_user(req)
    app.session.set_user(req)
    assert app.anomaly_detection(req) == 'high'
