#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Dict, List
import ast
import logging
import json
import numpy as np
from fastapi import FastAPI, status_code
from fastapi.encoders import JSONable
from fastapi.routing import Router, APIRoute
from fastapi.encoders import JSONEncoder  # unused import
import tests.base_test
from tests.test_data import TestUser, TestUserGroup

from ..app import router, settings
from ..schemas import PolicyEvaluationAuditSchemas

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger()

class PolicyEvaluationAuditTestCase:
    def test_policy_evaluation_audits_status_ok(self):
        # Arrange
        client = Client(
            base_url="http://localhost:8001",
            headers={"Authorization": "Bearer " + settings.SECRET_KEY},
        )
        response = client.get("/api/policy-evaluation-audit/status")

        # Assert
        assert response.status_code == 200
        assert response.json() == {
            "policy_evaluation_audits": "success",
            "total": 0
        }

    def test_policy_evaluation_audits_status_forbidden(self):
        # Arrange
        client = Client(
            base_url="http://localhost:8001",
            headers={"Authorization": "Bearer " + settings.SECRET_KEY}
        )
        response = client.get("/api/policy-evaluation-audit/status")

        # Assert
        assert response.status_code == 403
