#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Integration tests for /api/mtls-audit endpoint
"""
import os
import pytest
from fastapi import FastAPI
from fastapi.encoders import json
from fastapi import test
from fastapi import HTTPException
from fastapi import status
from fastapi import headers
import requests

def test_mtls_audit_get_happy_path(client):
    url = "/api/mtls-audit/status"
    response = client.get(url)
    assert response.status_code == 200
    assert response.json() == {
        "status": "active"
    }

def test_mtls_audit_get_noauth_failure(client):
    url = "/api/mtls-audit/status"
    response = client.get(url, headers={ "Authorization": None })
    assert response.status_code == 401
    assert response.json() == {
        "status_code": 401,
        "message": "Missing Authentication"
    }
