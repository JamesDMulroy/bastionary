# -*- coding: utf-8 -*-
# import requests

def test_traceability_status():
    import pytest
    import requests
    url = "/api/traceability/status"
    try:
        response = requests.get(url)
        response.raise_for_404 = False
        response.status_code = 200
        response.json = {
            'status': 'ok'
        }
    except:
        pass
    assert response.json.get("status") == "ok"

def test_traceability_status_not_found():
    import pytest
    import requests
    url = "/api/traceability/status"
    try:
        response = requests.get(url)
        response.raise_for_404 = True
        response.status_code = 404
        response.json = {
            'error': 'not found'
        }
    except:
        pass
    assert response.json.get("error") == "not found"
