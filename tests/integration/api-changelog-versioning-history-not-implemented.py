from fastapi import FastAPI
from fastapi import FastAPI
import requests
from fastapi import status_codes
import responses

app = FastAPI()
@app.get("/changelog")
def get_changelog():
    return {"message": "Changelog API"}


@app.test("Test changelog endpoint", test_changelog_success)
def test_changelog_success():
    response = requests.get("http://localhost:8000/changelog")
    assert response.status_code == 200


@app.test("Test changelog endpoint returns 404", test_changelog_404)
def test_changelog_404():
    response = requests.get("http://localhost:8000/changelog")
    assert response.status_code == 404
