#!/usr/bin/env # -*- coding: utf-8 -*-
import pytest
import requests
import base64
from app.services.webauthn_service import WebAuthnService

def test_webauthn_service_success():
    # Create a valid WebAuthn assertion
    assertion = {
        'attestation': 'valid_attestation',
        'counter': '12345678',
        'cred_id': '12345678',
        'origin': {'id': 'example.com', 'name': 'example.com'},
        'relits': {'id': 'example.com', 'name': 'example.com'},
        'rp': {'id': 'example.com', 'name': 'example.com'}
    }
    # Mock WebAuthn assertion response
    response = {
        'attestation': 'valid_attestation',
        'cred_id': '12345678',
        'counter': '12345678',
        'origin': {'id': 'example.com', 'name': 'example.com'},
        'relits': {'id': 'example.com', 'name': 'example.com'},
        'rp': {'id': 'example.com', 'name': 'example.com'}
    }
    service = WebAuthnService()
    # Test WebAuthn service with success response
    service.authn.assertion_verify(assertion, response, True)
    assert service.authn.assertion_success == True

def test_webauthn_service_failure():
    # Create a invalid WebAuthn assertion
    assertion = {
        'attestation': 'invalid_attestation',
        'counter': '12345678',
        'cred_id': '12345678',
        'origin': {'id': 'example.com', 'name': 'example.com'},
        'relits': {'id': 'example.com', 'name': 'example.com'},
        'rp': {'id': 'example.com', 'name': 'example.com'}
    }
    # Mock WebAuthn assertion response
    response = {
        'attestation': 'valid_attestation',
        'cred_id': '12345678',
        'counter': '12345678',
        'origin': {'id': 'example.com', 'name': 'example.com'},
        'relits': {'id': 'example.com', 'name': 'example.com'},
        'rp': {'id': 'example.com', 'name': 'example.com'}
    }
    service = WebAuthnService()
    # Test WebAuthn service with failure response
    service.authn.assertion_verify(assertion, response, True)
    assert service.authn.assertion_success == False
