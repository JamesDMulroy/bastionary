# -*- coding: utf-8 -*-

import pytest
import json
import requests
from unittest import mock

from fastapi import status
from fastapi.test import assert_response
from fastapi.testclient import TestClient
from fastapi import HTTPException
from main import get_bastion_ueba_score_status

class TestApp:
    def test_ueba_score_status_happy_path(self):
        client = TestClient(app)
        response = client.get('/api/ueba-score/status')
        assert response.status_code == status.HTTP_200_OK
        assert json.loads(response.content.decode()) == json.dumps({'data': {'status': 'ok'}})

    def test_ueba_score_status_not_found(self):
        client = TestClient(app)
        response = client.get('/api/ueba-score/non-existent-status')
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert response.content_type == 'application/json'
        assert json.loads(response.content.decode()) == json.dumps({'error': 'Not found'})
