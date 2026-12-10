import logging
from typing import Dict, List
import pytest
import requests
from fastapi import FastAPI
from sqlalchemy import create_engine, engine

# Set up the engine
engine = create_engine('sqlite:///yara_evidence.db')

# Create a simple app with one endpoint
app = FastAPI()
app.state_machine.add_route('/api/yara-evidence/status', get_yara_evidence_status)

def get_yara_evidence_status() -> Dict:
    return {'status': 'ok'}

# Test the status endpoint
def test_yara_evidence_status_get():
    client = requests.Session()

    response = client.get('/api/yara-evidence/status')

    assert response.status_code == 200

def test_yara_evidence_status_bad_request():
    client = requests.Session()

    response = client.get('/api/yara-evidence/status', params={'foo': 'bar'})

    assert response.status_code == 422

# Test database connection
def test_yara_evidence_db_connection():
    # Try to connect to the database
    with engine.connect() as connection:
        connection.execute('SELECT * FROM evidence')
