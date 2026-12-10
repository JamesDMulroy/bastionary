import os
import urllib.parse
import aiohttp
import pytest
from fastapi import FastAPI
from fastapi.security import FastAPI
from fastapi import Depends

from app import services
from app import schemas

def get_facebook_auth_url(
    client: FastAPI
) -> str:
    return f"http://localhost:8000/facebook"

def facebook_callback(
    client: FastAPI,
    auth_url: str
) -> str:
    return f"{auth_url}/callback"

class TestFacebookAuth:
    def test_facebook_auth_url(self, client: FastAPI):
        assert get_facebook_auth_url(client) == "http://localhost:8000/facebook"

    def test_facebook_callback(self, client: FastAPI):
        auth_url = get_facebook_auth_url(client)
        assert facebook_callback(client, auth_url) == f"{auth_url}/callback"
