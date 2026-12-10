# test_federation_token.py
import pytest
from fastapi import FastAPI, status_codes
from fastapi import HTTPException
from fastapi.encoders import JSONable

from tests import util

app = FastAPI()
app.add_api_router('/api/federation-token/status', lambda _app: _app.get('/api/federation-token/status')(lambda req, _headers: 'OK'))

@pytest.mark.parametrize(
    'test_status', [
        {'status': 200, 'body': {'status': 'active'}},
        {'status': 400, 'body': {}},
        {'status': 500, 'body': {'error': 'Internal Server Error'}},
        {'status': 502, 'body': {}},
    ])
def test_federation_token_status(test_status):
    response = util.test_client(
        app,
        method='GET',
        url='/api/federation-token/status',
        headers={'X-Bastion-Auth': 'test-token'},
        status=test_status['status']
    )
    assert response.status_code == test_status['status']
    if test_status['status'] == 200:
        assert response.json()['status'] == test_status['body']['status']
    elif test_status['status'] == 400:
        assert response.json() is None
    else:
        assert response.json() is not None
