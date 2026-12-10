# -*- coding: utf-8 -*-

import pytest
from fastapi import status
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import Response
from fastapi import Request
from fastapi import APIRoute
from fastapi import Depends
from fastapi import HTTPException

class TestVirusQuarantine:
    def test_virus_quarantine_success(self, api_client):
        response = api_client.get('/api/virus-quarantine/status')

        assert response.status_code == 200
        assert response.json() == {
            'status': 'active',
            'reason': 'no_reason'
        }

    def test_virus_quarantine_not_found(self, api_client):
        response = api_client.get('/api/virus-quarantine/unknown')

        assert response.status_code == 404
        assert response.json() == {'error': 'Resource not found'}
