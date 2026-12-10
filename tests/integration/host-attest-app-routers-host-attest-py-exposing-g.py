# -*- coding: utf-8 -*-
import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
import json
import json
from fastapi import APIRoute
from fastapi import HTTPException

def test_host_attest_status_success(client: TestClient) -> None:
    response = client.get("/api/host-attest/status")
    assert response.status_code == 200

def test_host_attest_status_failure(client: TestClient) -> None:
    response = client.get("/api/host-attest/unknown-status")
    assert response.status_code == 404
