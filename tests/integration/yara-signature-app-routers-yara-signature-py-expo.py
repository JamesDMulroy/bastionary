# -*- coding: utf-8 -*-
import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import responses
from fastapi import Request
from fastapi import Response
from fastapi import APIRoute
from fastapi import APIRouteHandler
from yara_signature import YaraSignatureAPI

def test_yara_signature_status():
    # Arrange
    app = FastAPI()
    yara_signature = YaraSignatureAPI()
    yara_signature.register(app)
    client = Client(app)

    # Act
    response = client.get('/api/yara-signature/status')

    # Assert
    assert response.status_code == status.HTTP_200_OK

def test_yara_signature_status_invalid():
    # Arrange
    app = FastAPI()
    yara_signature = YaraSignatureAPI()
    yara_signature.register(app)
    client = Client(app)

    # Act
    response = client.get('/api/yara-signature/invalidate')

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND

def test_yara_signature_status_invalid_path():
    # Arrange
    app = FastAPI()
    yara_signature = YaraSignatureAPI()
    yara_signature.register(app)
    client = Client(app)

    # Act
    response = client.get('/api/yara-signature/invalid-status')

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND
