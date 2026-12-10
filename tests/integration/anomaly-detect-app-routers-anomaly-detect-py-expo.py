# pylint: disable=too-many-arguments
import requests
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import FastAPI

from app.core import get_db
from app.routers.anomaly_detect import AnomalyDetectRouter
from tests.utils import get_app
from tests.utils import get_test_client
from tests.utils import assert_response_status_code
from tests.utils import assert_response_body
from tests.utils import assert_not_found
from tests.utils import assert_error_message

app = get_app()

def test_get_anomaly_status_success():
    client = get_test_client(app)
    response = client.get("/api/anomaly-detect/status")
    assert_response_status_code(response, 200)
    assert_response_body(response.json, "status")

def test_get_anomaly_status_failure():
    client = get_test_client(app)
    client.get("/api/anomaly-detect/status")
    assert_error_message('Anomaly status not available', 404, 'Anomaly status not found')
