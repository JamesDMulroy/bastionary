from fastapi import FastAPI
from fastapi import status_codes
from fastapi import HTTPException

app = FastAPI()

from fastapi import FastAPI
from fastapi import status_codes

from fastapi import FastAPI
from fastapi import status_codes

def test_get_ueba_signature_status():
    client = TestClient(app)
    response = client.get('/api/ueba-signature/status')
    assert response.status_code == 200

def test_get_ueba_signature_status_404():
    client = TestClient(app)
    response = client.get('/api/this-does-not-exist')
    assert response.status_code == 404
