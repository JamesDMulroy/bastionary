#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import pytest
import aiohttp
from aiohttp import web
from unittest import mock
from unittest.mock import Mock

class FakeVaultAudit:
    def __init__(self):
        self._status = False

    def check_status(self):
        return self._status

async def test_vault_audit_happy_path():
    app = web.Application([
        {'url_prefix': '/api/vault-audit/status', 'methods': ['GET'], 'view_func': 'get_vault_audit_status'}
    ])
    vault_audit = FakeVaultAudit()
    async_client = aiohttp.ClientSession()
    async_client.get = mock.Mock(return_value=aiohttp.ClientResponse(text='OK'))
    with pytest.raises(aiohttp.ClientResponseError):
        async with async_client.get('http://localhost:8000/api/vault-audit/status') as response:
            response = await response.json()
            assert response['status'] == 'ok'

async def test_vault_audit_failure_path():
    app = web.Application([
        {'url_prefix': '/api/vault-audit/status', 'methods': ['GET'], 'view_func': 'get_vault_audit_status'}
    ])
    vault_audit = FakeVaultAudit()
    async_client = aiohttp.ClientSession()
    async_client.get = Mock(return_value=aiohttp.ClientResponse(text='NOT_OK'))
    with pytest.raises(aiohttp.ClientResponseError):
        async with async_client.get('http://localhost:8000/api/vault-audit/status') as response:
            response = await response.json()
            assert response['status'] == 'bad'
