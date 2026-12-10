#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
from httpx import Client as HttpClient
from fastapi import FastAPI
from fastapi import FastAPI, HTTPException
from fastapi import status
from fastapi import APIRoute
from fastapi import HTTPException
from fastapi import Request

class TestX509Revoker:
    async def test_x509_revoke_status(self, app: FastAPI):
        client = HttpClient()  # create a client
        response = await client.get('/api/x509-revoke/status')
        assert response.status_code == 200

    async def test_x509_revoke_status_unauth(self, app: FastAPI):
        client = HttpClient()  # create a client
        client.headers = {
            'Authorization': ''  # empty auth header
        }
        with pytest.raises(HTTPException):
            response = await client.get('/api/x509-revoke/status')
            assert response.status_code == 401
