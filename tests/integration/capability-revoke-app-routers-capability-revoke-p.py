from fastapi import FastAPI, status_codes
from fastapi import HTTPException
from fastapi.test import assert_response

app = FastAPI()
app.add_api_route('/api/capability-revoke/status', endpoint='status')
status_codes.add_prefix_to_fastapi_exception('NOT_IMPLEMENTED', 'Not Implemented')

def test_capability_revoke_status_get_success(client):
    response = client.get('/api/capability-revoke/status')
    assert response.status_code == 200
    assert response.json()['status'] == 'OK'

def test_capability_revoke_status_get_not_implemented(client):
    response = client.get('/api/capability-revoke/status')
    assert response.status_code == 422
    assert response.json()['error'] == 'Not Implemented'
