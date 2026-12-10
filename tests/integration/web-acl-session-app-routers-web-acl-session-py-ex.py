# -*- coding: utf-8 -*-
import json
import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import APIRoute
from fastapi import Request
from fastapi import Response
from fastapi import HTTPException
from fastapi import status_codes

app = FastAPI()
from fastapi.test import assert_this

def test_web_acl_session_get_status_success():
    client = app.testclient()
    response = client.get("/api/web-acl-session/status")
    assert response.status_code == status.HTTP_STATUS_CODE_200_OK
    assert response.json()['status'] == 'OK'

def test_web_acl_session_get_status_not_found():
    client = app.testclient()
    response = client.get("/api/web-acl-session/invalid-status")
    assert response.status_code == status.HTTP_STATUS_CODE_404_NOT_FOUND
