import pytest

import numpy as np
import requests

from app.routers import rasp_alert
from app.routers import utils

def test_rasp_alert_status_happy_path():
    # Set up test environment
    rasp_alert_url = 'http://localhost:8000/api/rasp-alert/status'
    response = requests.get(rasp_alert_url)
    assert response.status_code == 200

def test_rasp_alert_status_failure_path():
    # Set up test environment
    rasp_alert_url = 'http://localhost:8000/api/rasp-alert/status'
    response = requests.get(rasp_alert_url + 'badrequest')
    assert response.status_code == 404
