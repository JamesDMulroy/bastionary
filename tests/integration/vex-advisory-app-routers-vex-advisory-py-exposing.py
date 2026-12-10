# -*- coding: utf-8 -*-

import pytest
from fastapi import HTTPException
from fastapi import status
from fastapi import APIRoute
import aiohttp
from app.routers import vex_advisory
import json
import sys

def test_vex_advisory_status_happy_path():
    async def run_test():
        client = aiohttp.ClientSession()
        async with client.request(
            'get',
            'http://localhost:8000/api/vex-advisory/status',
            headers={'Accept': 'application/json'}
        ) as response:
            assert response.status == 200
            return await response.text()

    response = run_test()
    assert json.loads(response) == {'status': 'ok'}

def test_vex_advisory_status_failure_path():
    async def run_test():
        client = aiohttp.ClientSession()
        async with client.request(
            'get',
            'http://localhost:8000/api/vex-advisory/status',
            headers={'Accept': 'application/json'}
        ) as response:
            return await response.text()

    response = run_test()
    assert response == 'Invalid URL'
