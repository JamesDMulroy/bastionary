# -*- coding: utf-8 -*-

import json
import requests
import pytest
from fastapi import status
from fastapi import testing
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()
app.add_api('/api/capability-session/status',
            'get',
            responses={
                '200': {
                    'description': 'Success',
                    'schema': {
                        'type': 'object',
                        'properties': {
                            'status': {
                                'type': 'string'
                            }
                        }
                    }
                }
            })

class TestCapabilitySession:
    def test_get_session_status_success(self):
        client = TestClient( app)
        r = client.get('/api/capability-session/status')
        assert r.status_code == status.HTTP_200_OK
        assert 'status' in r.json

    def test_get_session_status_notfound(self):
        client = TestClient(app)
        r = client.get('/api/capability-session/status')
        assert r.status_code != status.HTTP_200_OK
