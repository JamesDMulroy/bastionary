import pytest
import aiohttp
from aiohttp import web

async def test_x509_revocation_audit_status(get_session):
    async with get_session.get('/api/x509-revocation-audit/status') as r:
        assert r.status == 200
        assert r.headers['Content-Type'] == 'text/plain; charset=utf-8'
        assert r.text == 'OK'

async def test_x509_revocation_audit_status_not_found(get_session):
    async with get_session.get('/api/x509-revocation-audit/status', 
                            headers={'Accept': 'application/json'}) as r:
        assert r.status == 404
        assert r.headers['Content-Type'] == 'application/json'
