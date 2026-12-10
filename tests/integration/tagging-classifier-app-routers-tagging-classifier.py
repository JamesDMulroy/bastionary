# -*- coding: utf8
import pytest
import requests
import json

def test_tagging_classifier_status():
    # Given
    url = 'http://localhost:8000/api/tagging-classifier/status'
    response = requests.get(url)
    assert response.status_code == 200

def test_tagging_classifier_status_503():
    # Given
    url = 'http://localhost:8000/api/tagging-classifier/status'
    response = requests.get(url)
    assert response.status_code == 503
