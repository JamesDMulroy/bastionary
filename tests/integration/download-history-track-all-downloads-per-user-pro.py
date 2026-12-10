from typing import Dict, List, Any

import pytest
import requests

from app import definitions, utils

def test_bastionary_download_history_happy_path():
    response = requests.get(definitions.BASTIONARY_API_URL + 'download/history/')
    assert response.status_code == 200
    history = response.json()
    assert isinstance(history, list)
    assert len(history) > 0

def test_bastionary_download_history_missing_user():
    with pytest.raises(requests.exceptions.RequestError):
        response = requests.get(definitions.BASTIONARY_API_URL + 'download/history/123')
        assert response.status_code == 404
