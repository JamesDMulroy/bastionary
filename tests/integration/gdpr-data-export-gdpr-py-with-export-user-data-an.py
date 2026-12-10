# -*- coding: utf-8 -*-

import pytest
from app.services.compliance import (
    ExportUserRequest,
    AnonymizeUserRequest,
    ExportUserRequestFactory
)
from app.routers.gdpr import (
    ExportUserResponse,
    AnonymizeUserResponse
)
from app.routers.gdpr import (
    ExportUserEndpoint,
    AnonymizeUserEndpoint
)
import numpy as np

@pytest.mark.parametrize("export_request, expected_export_response", [
    (
        ExportUserRequest(
            user_id="1234",
            export_format="json"
        ),
        ExportUserResponse(user_id="1234", export_format="json")
    )
])
def test_export_user(export_request, expected_export_response):
    endpoint = ExportUserEndpoint()
    response = endpoint.handle(export_request)
    assert response.user_id == expected_export_response.user_id
    assert response.export_format == expected_export_response.export_format

@pytest.mark.parametrize("user_data, expected_anonymized_response", [
    (
        {"name": "John Doe", "email": "john@example.com"},
        AnonymizeUserResponse(user_data={"name": "John Doe", "email": "john@example.com"})
    )
])
def test_anonymize_user(user_data, expected_anonymized_response):
    endpoint = AnonymizeUserEndpoint()
    response = endpoint.handle(user_data)
    assert response.user_data["name"] == expected_anonymized_response.user_data["name"]
    assert response.user_data["email"] == expected_anonymized_response.user_data["email"]

@pytest.mark.parametrize("export_request, expected_export_response", [
    (
        ExportUserRequest(
            user_id="1234",
            data_retention_policy="delete"
        ),
        ExportUserResponse(user_id="1234", data_retention_policy="delete")
    )
])
def test_export_user_with_data_retention_policy(export_request, expected_export_response):
    endpoint = ExportUserEndpoint()
    response = endpoint.handle(export_request)
    assert response.user_id == expected_export_response.user_id
    assert response.data_retention_policy == expected_export_response.data_retention_policy

@pytest.mark.parametrize("user_data, expected_anonymized_response", [
    (
        {"name": "John Doe", "email": "john@example.com"},
        AnonymizeUserResponse(user_data={"name": "John Doe", "email": "john@example.com"})
    )
])
def test_anonymize_user_with_data_retention_policy(user_data, expected_anonymized_response):
    endpoint = AnonymizeUserEndpoint()
    response = endpoint.handle(user_data)
    assert response.user_data["name"] == expected_anonymized_response.user_data["name"]
    assert response.user_data["email"] == expected_anonymized_response.user_data["email"]

def test_export_user_invalid_request():
    endpoint = ExportUserEndpoint()
    response = endpoint.handle(ExportUserRequest(user_id="1234", export_format="invalid"))
    assert response.error == "Invalid export format"

def test_anonymize_user_invalid_request():
    endpoint = AnonymizeUserEndpoint()
    response = endpoint.handle({"user_id": "1234", "invalid_data": "invalid"})
    assert response.error == "Invalid user data"
