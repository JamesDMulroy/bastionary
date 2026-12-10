# -*- coding: utf-8

from flask import g, jsonify
from flask.testing import assert_template_not_rendered
from pytest import assert_raises
import json
import numpy as np

def test_identity_revocation_status_ok(client):
    rv = client.get('/api/identity-revocation/status')
    assert rv.status_code == 200

def test_identity_revocation_status_error(client):
    rv = client.get('/api/identity-revocation/status')
    assert rv.status_code == 500
    assert rv.json == {"error": "Internal Server Error"}
