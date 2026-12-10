# -*- coding: utf-8 -*-

import json
import requests

import pytest
from fastapi import FastAPI

from . import test_utils

class TestIdentityFederateAPI:
    def test_identity_federate_status(self, freezable_api, db):
        response = requests.get(f'{freezable_api.url}/api/identity-federate/status')

        assert response.status_code == 200

    def test_identity_federate_status_offline(self, freezable_api, db):
        # Simulate offline mode
        freezable_api.app.dependency_injector.dependency_map['database'].dependency_config['offline'] = True

        response = requests.get(f'{freezable_api.url}/api/identity-federate/status')

        assert response.status_code == 503
