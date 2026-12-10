# -*- coding: utf-8 -*-

import pytest
import requests
import os

def test_passkey_dev_docs():
    # Create a temporary file in the tests directory for the output HTML file
    tmp_file = "tests/developers.html"

    # Make a GET request to the app's /dev-docs endpoint
    response = requests.get("https://localhost:8000/developers")

    # Check the status code
    assert response.status_code == 200

    # Check the content type
    assert response.headers["Content-Type"] == "text/html"

    # Parse the HTML content
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(response.content, "html.parser")

    # Check that the WEBAUTHN.* sequence is present in the HTML
    assert soup.find("p", string="WEBAUTHN.*:").text == "WEBAUTHN.*"

    # Check that the registration and authentication procedures are documented
    assert soup.find("h2", string="Registration").text == "Registration"
    assert soup.find("h2", string="Authentication").text == "Authentication"

    # Check that fallback guidance is documented
    assert soup.find("h2", string="Fallback").text == "Fallback"

    # Check that the recovery posture is documented
    assert soup.find("h2", string="Recovery").text == "Recovery"

    # Check that the attestation expectations are documented
    assert soup.find("h2", string="Attestation").text == "Attestation"

    # Save the HTML file to the test directory
    with open(tmp_file, "w") as f:
        f.write(response.text)

def test_failing_passkey_dev_docs():
    # Make a GET request to an invalid endpoint
    response = requests.get("https://invalid-url:123")

    # Assert a failure
    assert response.status_code == 404
