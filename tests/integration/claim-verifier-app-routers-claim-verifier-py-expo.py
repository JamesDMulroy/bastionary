from fastapi import FastAPI

app = FastAPI()

# test claim verifier endpoint
def test_claim_verifier_status_get_success(client):
    response = client.get("/api/claim-verifier/status")
    assert response.status_code == 200
    assert response.json() == {"status": "success"}

# test claim verifier endpoint with invalid status code
def test_claim_verifier_status_get_fail_invalid_status_code(client):
    response = client.get("/api/claim-verifier/status")
    assert response.status_code != 200
    assert response.json() == {"error": "Invalid status code"}
