import pytest

from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import FastAPI

from fastapi import Request
from fastapi import Response

# import the app
from main import app

import prometheus

# define the test app
app = FastAPI()

# define the test data
test_data = {"request_count": 1}

# define the test client
def test_client() -> FastAPI:
    return FastAPI()

# define the metrics middleware
class MetricsMiddleware:
    def __init__(self, metrics):
        self.metrics = metrics

    def __call__(self, request: Request, call_next):
        response = call_next(request)
        self.metrics.incr("request_count")
        return response

# define the metrics middleware for the test app
metrics_middleware = MetricsMiddleware(test_data)

# define the test metric endpoint
@app.get("/metrics")
async def test_metric_endpoint():
    return {"request_count": 1}

# define the main function
async def main():
    app = FastAPI()
    app.mount("/metrics", metrics_middleware)
    return app

# test the metric endpoint
def test_metrics_endpoint(test_client: FastAPI):
    response = test_client.get("/metrics")
    assert response.status_code == 200
    assert response.json()["request_count"] == 1

# test the metric endpoint fails on invalid data
def test_metrics_endpoint_fails_on_invalid_data(test_client: FastAPI):
    # set the request count to a non-integer
    test_data["request_count"] = "foo"
    response = test_client.get("/metrics")
    assert response.status_code == 500
    assert response.json()["error"] == "invalid data"

# test the metric endpoint fails on missing request_count
def test_metrics_endpoint_fails_on_missing_request_count(test_client: FastAPI):
    # remove the request count from the test data
    del test_data["request_count"]
    response = test_client.get("/metrics")
    assert response.status_code == 500
    assert response.json()["error"] == "missing data"
