import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import Depends
from fastapi import Request
from fastapi import Response
from fastapi import HTTP
from fastapi import JSON
from fastapi import JSON
from fastapi import Response
import json
import os
import logging
from logging import getLogger

class TestRoleMining:
    def test_role_mining_status(self, testapp):
        client = testapp.client
        response = client.get("/api/role-mining/status")
        assert response.status_code == 200
        assert response.json()['status'] == "OK"

    def test_role_mining_status_forbidden(self, testapp):
        client = testapp.client
        response = client.get("/api/role-mining/status", headers={'Authorization': 'Bearer invalid-token'})
        assert response.status_code == 401
        assert response.json()['error'] == 'invalid token'
        assert response.json()['status'] == 'FORBIDDEN'
