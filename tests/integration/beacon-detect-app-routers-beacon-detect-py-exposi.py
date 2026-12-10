# -*- coding: utf-8 -*-
import json
import os
from datetime import datetime
from typing import Dict, Set, Any
from fastapi import HTTPException

from . import main
from . import app  # noqa: F401
from . import db  # noqa: F401
from .models import User  # noqa: F401
import fastapi
import pytest
import requests
from unittest.mock import patch
import json
import uuid
import secrets

def test_beacon_detect_status(get_client):
    api_url = 'http://localhost:8000/api/beacon-detect/status'
    response = get_client().get(
        f'{api_url}').json()
    assert response == {'message': 'status: OK'}

def test_beacon_detect_status_no_beacons(get_client):
    api_url = 'http://localhost:8000/api/beacon-detect/status'
    response = get_client().get(
        f'{api_url}').json()
    assert response == {'message': 'No beacons found'}
