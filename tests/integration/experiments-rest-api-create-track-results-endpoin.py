"""
import pytest
import json
from app import create_app, db
from app.schemas import ExperimentSchema, ExperimentDefinition
from testutils import assert_response_ok, assert_response_error
from tests import client

def test_experiment_create_success(client):
    # Create a new experiment
    response = client.create_experiment(
        name='new_experiment',
        description='This is a new experiment',
        tags=['machine-learning', 'nlp'],
        tags_string=', ".tag1, .tag2, .tag3"
    )
    assert response.status_code == 201
    # Check that the experiment is created in the database
    response = client.get_experiment(response.json['id'])
    assert response.json['name'] == 'new_experiment'
    assert response.json['description'] == 'This is a new experiment'
    assert response.json['tags'] == ['machine-learning', 'nlp']

def test_experiment_create_invalid_request(client):
    # Create an invalid experiment
    response = client.create_experiment(
        name='invalid_experiment',
        description=None,
        tags=None
    )
    assert response.status_code == 400
    # Check that the experiment was not created
    response = client.get_experiment(9999999999)
    assert response.json['error'] == 'Invalid request'
"""
