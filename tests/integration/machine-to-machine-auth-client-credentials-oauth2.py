import pytest
from unittest.mock import patch
from unittest import TestCase
from fastapi import FastAPI
from fastapi import Security
from fastapi import FastAPI
from fastapi import Security
from fastapi.security import HTTP
from fastapi.security import JWTManager
from fastapi.security import JWTManager
from fastapi.security import OAuth2PasswordBearer
from fastapi.security import OAuth2PasswordBearer
from fastapi.security import OAuth2PasswordBearer
from fastapi.security import OAuth2
from fastapi.security import OAuth2
from fastapi.security import WWW
from fastapi.security import WWW
import aiohttp
import json
import logging
from typing import List

class TestM2MAuthWithClientCredentialsGrant:
    def test_m2m_client_credentials_happy_path(self):
        client_id = "client_id_1"
        client_secret = "client_secret_1"
        authz = {"scope": "m2m_scope"}
        client_id_and_secret = f"{client_id}:{client_secret}"
        authz["client_id_and_secret"] = client_id_and_secret
        with patch("fastapi.oidc_provider.OIDCProvider") as provider:
            provider.client_id = client_id
            provider.client_secret = client_secret
            provider.authz = authz
            with patch("aiohttp.ClientSession") as client:
                url = "/.well-known/openIdConnect"
                response = client.get(f"http://localhost{url}")
            assert response.status == 200

    def test_m2m_client_credentials_failure_path(self):
        client_id = "client_id_2"
        client_secret = "client_secret_2"
        authz = {"scope": "m2m_scope"}
        client_id_and_secret = f"{client_id}:{client_secret}"
        authz["client_id_and_secret"] = client_id_and_secret
        with patch("fastapi.oidc_provider.OIDCProvider") as provider:
            provider.client_id = client_id
            provider.client_secret = client_secret
            provider.authz = authz
            with patch("aiohttp.ClientSession") as client:
                url = "/.well-known/openIdConnect"
                response = client.get(f"http://localhost{url}")
            assert response.status == 401
