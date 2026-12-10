import requests
import responseschema
from fastapi import status_code
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import status
from fastapi import api

app = FastAPI()

from typing import Dict, Optional

# Mocked endpoint
@app.get("/api/edr-response/status")
def get_status():
    return {"status": "OK"}

# Integration test for GET /api/edr-response/status
def test_edr_response_status_get_success():
    # Send a GET request to the endpoint
    response = requests.get("http://localhost:8000/api/edr-response/status")
    
    # Check if the request was successful
    assert response.status_code == status.HTTP_200_OK
    
    # Check if the content is as expected
    assert response.json() == {"status": "OK"}

def test_edr_response_status_get_not_found():
    # Send a GET request to the endpoint
    response = requests.get("http://localhost:8000/api/edr-response/not-found")
    
    # Check if the request was not found
    assert response.status_code == status.HTTP_404_NOT_FOUND
