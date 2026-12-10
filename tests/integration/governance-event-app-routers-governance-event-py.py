# test_governance_event.py
import pytest
from fastapi import main

async def test_get_governance_event_status():
    client = main.Client()
    response = await client.get("/api/governance-event/status")
    assert response.status_code == 200

def test_get_governance_event_status_failure():
    client = main.Client()
    response = await client.get("/api/governance-event/status")
    assert response.status_code == 404
