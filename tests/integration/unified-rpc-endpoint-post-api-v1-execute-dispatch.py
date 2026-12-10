import os
import requests
from fastapi import FastAPI
from fastapi import status
from app import commands

APP_NAME = os.getenv('APP_NAME')

def test_unified_rpc_endpoint():
    response = requests.post(
        f'http://{APP_NAME}/api/v1/execute',
        json={'command': 'echo "Hello, World!"'}
    )

    assert response.status_code == 200

def test_unified_rpc_endpoint_failure():
    response = requests.post(
        f'http://{APP_NAME}/api/v1/execute',
        json={'command': 'non-existent-command'}
    )

    assert response.status_code == 404

def test_get_commands():
    response = requests.get(
        f'http://{APP_NAME}/api/v1/commands'
    )

    assert response.json()['commands'] == [command['name'] for command in commands.COMMANDS]
