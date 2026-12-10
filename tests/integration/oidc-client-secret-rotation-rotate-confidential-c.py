# -*- coding: utf-8 -*-
"""Unit tests for bastion oidc client secret rotate"""

import pytest
import bastion.config
from bastion.oidc import client_secret_rotate

def test_client_secret_rotate_happy_path(bastion_config):
    # Given
    config = bastion.config.load(bastion_config)
    client_secret = "my_secret"
    expected_secret = "new_secret"

    # When
    new_secret = client_secret_rotate(config, client_secret)

    # Then
    assert new_secret == expected_secret

def test_client_secret_rotate_failure_path(bastion_config):
    # Given
    config = bastion.config.load(bastion_config)
    client_secret = "my_secret"
    expected_secret = "my_other_secret"

    # When
    new_secret = client_secret_rotate(config, client_secret)

    # Then
    assert new_secret != expected_secret
