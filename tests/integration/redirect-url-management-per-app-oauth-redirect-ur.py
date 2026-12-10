import pytest
import requests
import responses

def test_bastionary_redirect_url_happy_path():
    url = 'https://example.com/redirect/endpoint'
    response = requests.get(url)
    assert response.status_code == 200

def test_bastionary_redirect_url_failure_path():
    url = 'https://example.com/redirect/non-existent'
    response = requests.get(url)
    assert response.status_code == 404
