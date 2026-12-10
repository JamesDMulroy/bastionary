# -*- coding: utf-8 -*-
from __future__ import absolute_import, division, print_function, unicode_literals

import pytest
import json
import os
import random
import string
import sys
import time
from unittest import mock
from alembic import utils
from alembic import config
from app import app
from app import db
from app import model
from app import settings

def test_compliance_and_experiments_success():
    # Create a new session.
    session = model.Session()
    # Create a mock user.
    user_id = 1
    # Create mock data for compliance and experiments.
    compliance = {"id": 1, "status": "active"}
    experiments = {"id": 1, "name": "test_experiments", "description": "Test experiment."}
    # Insert into the database.
    session.add(compliance)
    session.add(experiments)
    # Get the compliance and experiment information.
    compliance = model.Compliance.query.get(id=1)
    experiments = model.Experiment.query.get(id=1)
    assert compliance.id == 1
    assert compliance.status == "active"
    assert experiments.id == 1
    assert experiments.name == "test_experiments"
    assert experiments.description == "Test experiment."
    # Clean up.
    session.delete(compliance)
    session.commit()
    session.delete(experiments)
    session.commit()

def test_compliance_and_experiments_failure():
    # Create a new session.
    session = model.Session()
    # Create mock data for compliance and experiment.
    compliance = model.Compliance(id=5, status="inactive")
    experiments = model.Experiment(id=5, name="test_experiments", description="Test experiment.")
    # Insert into the database.
    session.add(compliance)
    session.add(experiments)
    # Get the compliance and experiment information.
    compliance = model.Compliance.query.get(id=5)
    experiments = model.Experiment.query.get(id=5)
    assert compliance.id == 5
    assert compliance.status == "inactive"
    assert experiments.id == 5
    assert experiments.name == "test_experiments"
    assert experiments.description == "Test experiment."
    # Test compliance is inactive.
    assert compliance.status == "inactive"
    # Clean up.
    session.delete(compliance)
    session.delete(experiments)
    session.commit()
