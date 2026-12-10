#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
import responses
import requests
import json
from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import status
from fastapi import responses
from fastapi import status
import unittest

from fastapi import HTTPException

from firmwareservice import get_firmware_audit_status

from fastapi import FastAPI

from fastapi import responses

class TestFirmwareAuditStatusAPI(unittest.TestCase):
    def test_firmware_audit_status(self):
        with responses.RequestAndResponses() as ctx:
            app = FastAPI()
            app.add_api_route('/api/firmware-audit/status', endpoint=get_firmware_audit_status)
            response = ctx.get('/api/firmware-audit/status')
            assert response.status_code == 200
            assert response.json()['status'] == 'ok'

    def test_firmware_audit_status_not_found(self):
        with responses.RequestAndResponses() as ctx:
            app = FastAPI()
            app.add_api_route('/api/firmware-audit/status', endpoint=get_firmware_audit_status)
            response = ctx.get('/api/firmware-audit/status', status_code=404)
            assert response.status_code == 404
            assert response.json()['message'] == 'Firmware not found'
