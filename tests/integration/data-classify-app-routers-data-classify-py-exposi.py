import pytest
from fastapi import FastAPI
from fastapi import status_codes
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import Route
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import Route
from data_classify import main
from data_classify import DataClassifier
from data_classify import data_classify
from data_classify import classify_data
import json
import numpy as np

app = FastAPI()
api = API

class TestMain:
    def test_main(self):
        client = TestClient()
        res = client.get('/api/data-classify/status')
        assert res.status_code == 200

class TestClassifyDataFailure:
    def test_main(self):
        client = TestClient()
        try:
            client.get('/api/data-classify/invalid/status')
            assert False
        except HTTPException:
            assert True
