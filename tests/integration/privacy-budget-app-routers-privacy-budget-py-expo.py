# -*- coding: utf-8 -*-
import pytest
import requests
from app.routers.privacy_budget import PrivacyBudget

def test_privacy_budget_happy_path():
    # Set up test environment
    url = '/api/privacy-budget/status'
    response = requests.get(url)
    assert response.status_code == 200

def test_privacy_budget_failure_path():
    # Set up test environment
    url = '/api/privacy-budget/non-existent-status'
    response = requests.get(url)
    assert response.status_code == 404
