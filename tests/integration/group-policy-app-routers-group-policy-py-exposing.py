# -*- coding: utf-8 -*-

import json
from flask import Flask, request, jsonify
from unittest import main as unittest
from app.routers.group_policy import GroupPolicyAPI
from tests.base_case import BaseTestCase

app = Flask(__name__)
app.config['TESTING'] = True

def test_group_policy_get_success():
    # setup
    api = GroupPolicyAPI()
    client = app.test_client()

    # test
    response = client.get('/api/group-policy/status')
    assert response.status_code == 200
    data = json.loads(response.data.decode('utf-8'))
    assert data['status'] == 'ok'

    # teardown
    pass

def test_group_policy_get_failure():
    # setup
    api = GroupPolicyAPI()

    # test
    response = api.get('non-existent-path')
    assert response.status_code == 404

    # teardown
    pass
