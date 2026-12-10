# -*- coding: utf-8 -*-
import pytest
import requests
from fastapi import FastAPI
from fastapi import status
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import Response
from fastapi import status
from fastapi import Response
import json
import json
import os
import sys
import requests
import json
import pytest
import json
import requests
import pytest
import fastapi
from fastapi import status

class TestGovernanceAttest:
    def __init__(self, client: FastAPI, tmpdir: str):
        self.client = client
        self.tmpdir = tmpdir

    def test_governance_attest_status(self):
        response = self.client.get("/api/governance-attest/status")
        assert response.status_code == 200
        assert response.json() == {
            "status": "ok"
        }

    def test_governance_attest_status_failure(self):
        response = self.client.get("/api/governance-attest/unknown-status")
        assert response.status_code == 500
        assert "An error occurred" in response.json()['message']
