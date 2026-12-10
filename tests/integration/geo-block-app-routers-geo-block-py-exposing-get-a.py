"""
from fastapi import status, HTTPException, FastAPI
from fastapi import FastAPI
from pytest import assert
import pytest
import json
from fastapi import test_client
from fastapi import FastAPI, responses
from fastapi import test_client
import json

def test_get_geo_block_status():
    test_app = FastAPI()
    client = test_client(test_app)
    response = client.get('/api/geo-block/status')
    assert response.status_code == 200
    assert response.json == {}
    return response

def test_get_geo_block_status_error():
    test_app = FastAPI()
    test_app.mount('/api/geo-block/status', ExceptionHandler)
    client = test_client(test_app)
    response = client.get('/api/geo-block/status')
    assert response.status_code == 500
    return response
"""
class ExceptionHandler(Exception):
    def __get__(self):
        return Exception('Internal Server Error')
