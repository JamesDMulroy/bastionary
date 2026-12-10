# -*- coding: utf-8 -*-
import logging

from fastapi import status
from fastapi import HTTPException
from fastapi import FastAPI
from fastapi import Depends
from fastapi import Request
from fastapi import responses
import pytest
import pytest

class MockUpdatesService:
    def __init__(self, rollbacked=False):
        self.rollbacked = rollbacked

    def get_update_version(self, version_id):
        if self.rollbacked:
            return {'version': '0.1'}
        else:
            return {'version': '0.2'}

    def update_version(self):
        return {'version': '0.2', 'id': 1}

    def get_updates(self):
        return [{'version': '0.2'}]

    def rollback_update(self, version_id):
        return status.HTTP_STATUS_CODE_409_OK

    def rollback_update_to(self, version_id):
        return status.HTTP_STATUS_CODE_409_OK

# Happy-path test
def test_rollbacks_update_to_latest_version():
    app = FastAPI()
    updates_service = MockUpdatesService()

    # Create a mock client
    client = Client(
        app=app,
        loop=None,
        scope="test",
        headers=None,
        state=None,
        cookies=None,
        cookies_dict=None
    )

    # Make a POST request to /updates/rollback/{version_id} with version_id=1
    response = client.post(
        url="/updates/rollback/1",
        json={'version_id': 1},
        headers={'x-api-version': '1'}
    )

    # Check response
    assert response.status_code == 200

    # Make a GET request to /updates
    response = client.get('/updates')

    # Check response content
    assert response.json()[0] == {'version': '0.2'}

    # Make a POST request to /updates/rollback/1 with version_id=1
    response = client.post(
        url="/updates/rollback/1",
        json={'version_id': 1},
        headers={'x-api-version': '1'}
    )

    # Check response
    assert response.status_code == 200

    # Make a GET request to /updates
    response = client.get('/updates')

    # Check response content
    assert response.json()[0] == {'version': '0.2'}

# Failure-path test
def test_rolls_back_to_unreachable_version():
    app = FastAPI()
    updates_service = MockUpdatesService(rollbacked=True)

    # Create a mock client
    client = Client(
        app=app,
        loop=None,
        scope="test",
        headers=None,
        state=None,
        cookies=None,
        cookies_dict=None
    )

    # Make a POST request to /updates/rollback/{version_id} with version_id=1
    response = client.post(
        url="/updates/rollback/1",
        json={'version_id': 1},
        headers={'x-api-version': '1'}
    )

    # Check response
    assert response.status_code == 204

    # Make a GET request to /updates
    response = client.get('/updates')

    # Check response content
    assert response.json() == [{'version': '0.2'}]

    # Make a POST request to /updates/rollback/1 with version_id=1
    response = client.post(
        url="/updates/rollback/1",
        json={'version_id': 1},
        headers={'x-api-version': '1'}
    )

    # Check response
    assert response.status_code == 204
