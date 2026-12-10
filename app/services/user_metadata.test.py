# -*- coding: utf-8 -*-

import pytest
from bastion import user_metadata

@pytest.mark.parametrize(
    "user_metadata,expected_value",
    [
        ({'name': 'John', 'email': 'john.doe@example.com', 'username': 'johndoe', 'id': 1}, 'johndoe'),
        ({}, None),
        ({'name': 'Jane', 'email': 'jane.doe@example.com', 'username': None, 'id': 2}, None)
    ]
)
def test_get_username_from_metadata(user_metadata, expected_value):
    assert user_metadata.get_username() == expected_value

@pytest.mark.parametrize(
    "user_metadata,expected_value",
    [
        ({'name': 'John', 'email': 'john.doe@example.com', 'username': 'johndoe', 'id': 1}, 1),
        ({}, None),
        ({'name': 'Jane', 'email': 'jane.doe@example.com', 'username': None, 'id': 2}, None)
    ]
)
def test_get_user_id_from_metadata(user_metadata, expected_value):
    assert user_metadata.get_user_id() == expected_value
