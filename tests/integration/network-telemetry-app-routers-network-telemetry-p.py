#!/usr/bin/env python
"""
network_telemetry.py
"""

import json
import os
from fastapi import status
from fastapi import Depends
from fastapi import APIRouter
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import Response

from fastapi import HTTPException

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import Column
from sqlalchemy import Integer

from typing import List, Dict
from typing import Optional

from sqlalchemy.types import JSON

from sqlalchemy import text
from sqlalchemy import select

from typing import Tuple
from typing import cast

from fastapi.encoders import json
from fastapi import status_codes

from fastapi import HTTPException

from sqlalchemy import exceptions

from sqlalchemy import exception

import network_telemetry

import unittest
import pytest

class NetworkTelemetryStatusAPI:
    def get_network_telemetry_status(self):
        return {'status': 'ok'}

class NetworkTelemetryService:
    def __init__(self, app: FastAPI):
        self.app = app
        self.engine = create_engine('postgresql://user:password@localhost:5432/database')
        self.session = sessionmaker(self.engine)()

    def get_network_telemetry_status(self):
        with self.session.begin() as session:
            result = session.execute(text('SELECT status FROM network_telemetry_status'))
            return result.first()[0]

class TestNetworkTelemetryStatusAPI(unittest.TestCase):
    @pytest.mark.parametrize('status', [200, 500])
    def test_get_network_telemetry_status(self, status: int):
        app = FastAPI()
        self.network_telemetry_service = NetworkTelemetryService(app)
        with app.test_client() as client:
            response = client.get('/api/network-telemetry/status')
            assert response.status_code == status

class TestNetworkTelemetryService(unittest.TestCase):
    def test_get_network_telemetry_status(self):
        app = FastAPI()
        self.network_telemetry_service = NetworkTelemetryStatusAPI(app)
        result = self.network_telemetry_service.get_network_telemetry_status()
        assert result == {'status': 'ok'}

if __name__ == '__main__':
    unittest.main()
