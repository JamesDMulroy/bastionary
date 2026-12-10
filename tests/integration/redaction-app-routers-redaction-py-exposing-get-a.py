# -*- coding: utf-8 -*-
import json
import requests
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import HTTPException
from fastapi import FastAPI
from unittest.mock import patch
from unittest import skip
from unittest import TestCase
from tests import TestBase

class TestRedaction(TestBase):
    def test_redaction_status(self):
        with patch("app.main.get_db"):
            response = self.get("/api/redaction/status")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], "ok")

    def test_redaction_status_no_connection(self):
        with patch("app.main.get_db", return_value=None):
            response = self.get("/api/redaction/status")
            self.assertEqual(response.status_code, 500)
            self.assertEqual(response.json()["error"], "database not connected")
