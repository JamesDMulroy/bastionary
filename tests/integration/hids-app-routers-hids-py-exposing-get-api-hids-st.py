from fastapi import FastAPI

app = FastAPI()

@app.get("/api/hids/status")
def get_status():
    return {"status": "ok"}

def test_hids_status(app, client):
    response = client.get("/api/hids/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_hids_status_no_response(app, client):
    response = client.get("/api/hids/status")
    assert response.status_code == 500
    assert "Internal Server Error" in response.text
