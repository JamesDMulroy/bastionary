# -*- coding: utf-8 -*-

import pytest
import json
import requests
import os
import time
from fastapi import HTTPException, Request
from fastapi import FastAPI
from fastapi import HTTPException, Request
from fastapi import responses

class TestPresignedDownload:
    async def test_presigned_download_happy_path(self, app: FastAPI):
        # Setup
        presign_url = '/downloads/presign/12345'
        presign_ttl = 5  # 5 minutes
        # Set headers
        headers = {
            'X-Presign-URL': presign_url,
            'X-Presign-TTL': str(presign_ttl),
            'X-Presign-Authorization': 'test-auth-token'
        }

        # Make request
        response = requests.get(f'{app.reverse('download_url')}/12345',
                             headers=headers,
                             allow_redirects=False)

        # Verify status code and body
        assert response.status_code == 200
        assert 'presigned_url' in response.headers['Content-Download-URL']

    def test_presigned_download_invalid_ttl(self, app: FastAPI):
        # Set up
        presign_url = '/downloads/presign/12345'
        presign_ttl = 0  # Invalid TTL

        # Make request
        with pytest.raises(requests.RequestException):
            requests.get(f'{app.reverse('download_url')}/12345',
                        headers={'X-Presign-TTL': str(presign_ttl)},
                        allow_redirects=False)
