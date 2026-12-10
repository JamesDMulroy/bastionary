import json
import pytest
from fastapi import status_codes
from fastapi import responses
from fastapi import tests
from fastapi import client
from fastapi import api

def test_per_machine_activation_tracking():
    # Given
    machine_id = 'machine123'
    key = 'key123'
    activate_data = json.dumps({ 'key': key, 'machine_id': machine_id, 'timestamp': '2022-01-01T00:00:00' })
    deactivate_data = json.dumps({ 'key': key, 'machine_id': machine_id, 'timestamp': '2022-01-02T00:00:00' })

    # When
    # Activate machine
    resp = client.post(
        url=f'/license/{key}/machines/activate', 
        headers={'Content-Type': 'application/json'},
        data=activate_data
    )
    assert resp.status_code == 200

    # Get machines
    resp = client.get(f'/license/{key}/machines')
    assert resp.status_code == 200
    expected = json.loads('''
    [
        {
            "machine_id": "machine123", 
            "timestamp": "2022-01-02T00:00:00", 
            "label": "active"
        }
    ]
    ''')
    assert json.loads(resp.text) == expected

    # Deactivate machine
    resp = client.delete(f'/license/{key}/machines/{machine_id}', headers={'Content-Type': 'application/json'})
    assert resp.status_code == 200

    # Get machines again
    resp = client.get(f'/license/{key}/machines')
    assert resp.status_code == 200
    expected = json.loads('''
    [
        {
            "machine_id": "machine123", 
            "timestamp": "2022-01-02T00:00:00", 
            "label": "inactive"
        }
    ]
    ''')
    assert json.loads(resp.text) == expected

def test_per_machine_activation_tracking_deactivate_fails_with_unauthorized():
    # Given
    machine_id = 'machine123'
    key = 'key123'
    deactivate_data = json.dumps({ 'key': key, 'machine_id': machine_id, 'timestamp': '2022-01-02T00:00:00' })

    # When
    # Deactivate machine with wrong key
    resp = client.delete(f'/license/{machine_id}/machines/{machine_id}', headers={'Content-Type': 'application/json'})
    assert resp.status_code == 401
