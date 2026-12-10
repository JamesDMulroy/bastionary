# test_oauth_consent.py
import pytest
import aiohttp
from aiohttp import web
import json
from unittest import mock
from app.routers.oauth_consent import OAuthConsentRouter

async def test_oauth_consent_status_ok():
    app = web.Application()
    router = OAuthConsentRouter()
    client = aiohttp.ClientSession()
    response = await router.resolve({'path': '/api/oauth-consent/status'}, client)
    assert response.status == 200
    assert response.json == {'status': 'OK'}

async def test_oauth_consent_status_ko():
    app = web.Application()
    router = OAuthConsentRouter()
    client = aiohttp.ClientSession()
    response = await router.resolve({'path': '/api/oauth-consent/unknown_status'}, client)
    assert response.status == 404
    assert response.text == 'Not Found'
