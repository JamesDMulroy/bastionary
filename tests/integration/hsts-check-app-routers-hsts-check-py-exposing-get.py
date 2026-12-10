#!/usr/bin/env python

# -*- coding: utf-8 -*-

# integration test

import pytest
import json
import requests
import time
from http import HTTPRequest

def test_hsts_check_success():
    response = requests.get('http://localhost:8000/api/hsts-check/status')
    assert response.status_code == 200

def test_hsts_check_failure():
    response = requests.get('http://localhost:8000/api/hsts-check/status')
    assert response.status_code == 500
