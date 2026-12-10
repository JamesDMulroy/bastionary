from fastapi import FastAPI
from fastapi import HTTPException
import pytest
from fastapi import status
from fastapi import Request, Response
import requests
import numpy as np

class Router:
    def __init__(self, app):
        self.app = app

    def get(self, path: str):
        return self.app.get(path)

app = FastAPI()

@app.get("/api/host-isolate/status")
async def get_status():
    return {"status": "OK"}

router = Router(app)
get = router.get("/api/host-isolate/status")

def test_host_isolate_status():
    res = requests.get(get.url)
    assert res.status_code == 200

def test_host_isolate_status_unimplemented():
    get = router.get("/api/host-isolate/status")  # Intentionally incorrect path
    res = requests.get(get.url)
    assert res.status_code == 404
