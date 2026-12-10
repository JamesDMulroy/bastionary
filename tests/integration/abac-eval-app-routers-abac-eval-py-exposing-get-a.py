from fastapi import FastAPI
import pytest
from fastapi import status
from typing import Dict, List
from fastapi.encodings import AbacEval
import requests

def _check_status(api: FastAPI, abac_eval: AbacEval):
    resp = api.get('/api/abac-eval/status')
    assert resp.status_code == 200

def test_abac_eval_status_success():
    app = FastAPI()
    abac_eval = AbacEval()
    app.dependency_injector.binder.bind('AbacEval', abac_eval)
    _check_status(app, abac_eval)

def test_abac_eval_status_failure():
    app = FastAPI()
    abac_eval = None
    app.dependency_injector.binder.bind('AbacEval', abac_eval)
    _check_status(app, abac_eval)
