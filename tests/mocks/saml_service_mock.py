from typing import List, Dict, TypeVar

from bastion import saml_service
import unittest

# Factory to generate a mock SAML Service instance
def get_mock_service() -> saml_service.SAMLService:
    return saml_service.SAMLService()

# Factory to generate a mock SAML Response instance
def get_mock_response() -> saml_service.SAMLResponse:
    return saml_service.SAMLResponse()

# Factory to generate a mock SAML Message instance
def get_mock_message() -> saml_service.SAMLMessage:
    return saml_service.SAMLMessage()

# Factory to generate a mock SAML Subject instance
def get_mock_subject() -> saml_service.SAMLSubject:
    return saml_service.SAMLSubject()
