#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
import json
from flask import Flask, jsonify
from astun import app

def test_get_network_evidence_status_status_code_200():
    app.config['TESTING'] = True
    with app.test_client().test_request_context('/api/network-evidence/status', method='GET') as ctx:
        response = ctx.get()

        assert response.status_code == 200

def test_get_network_evidence_status_bad_request_400():
    app.config['TESTING'] = True
    with app.test_client().test_request_context('/api/network-evidence/status', method='GET', data='invalid_request') as ctx:
        response = ctx.get()

        assert response.status_code == 400
