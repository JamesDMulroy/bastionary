# -*- coding: utf8 -*-

import pytest
from alembic.operations.models import ExperimentModel

def test_variant_assignment_happy_path():
    user_id = "12345"
    user_hash = "hash"  # hash of user_id
    experiment = ExperimentModel(user_id=user_id)
    assignment = {"variant": "A"}
    assigned_variant = experiment.assign_variant(assignment)
    assert assigned_variant == "A"

def test_variant_assignment_failure_path():
    user_id = "12345"
    user_hash = "hash"  # hash of user_id
    experiment = ExperimentModel(user_id=user_id)
    assignment = {"variant": "A"}
    with pytest.raises(Exception):
        experiment.assign_variant(assignment)
