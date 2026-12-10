#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
import numpy as np
import torch
from saml_config import SamlConfig

class TestSamlConfig:
    def test_saml_config(self):
        # Create a mock configuration file
        config = {
            'saml:enabled': True,
            'saml:orgs': ['org1', 'org2'],
            'saml:secret_key': 'my_secret_key',
        }

        # Create the model
        model = SamlConfig()

        # Assert that the model is correctly configured
        assert model.enabled == config['saml:enabled']
        assert model.orgs == config['saml:orgs']
        assert model.secret_key == config['saml:secret_key']

        # Test the failure path
        config['saml:enabled'] = False
        with pytest.raises(Exception):
            model = SamlConfig()

    def test_saml_config_missing_orgs(self):
        # Create a mock configuration file with missing 'orgs' key
        config = {
            'saml:enabled': True,
            'saml:secret_key': 'my_secret_key',
        }

        # Create the model
        with pytest.raises(Exception):
            model = SamlConfig()

    def test_saml_config_invalid_secret_key(self):
        # Create a mock configuration file with invalid 'secret_key' type
        config = {
            'saml:enabled': True,
            'saml:orgs': ['org1', 'org2'],
            'saml:secret_key': None,
        }

        # Create the model
        with pytest.raises(Exception):
            model = SamlConfig()

    def test_saml_config_invalid_orgs_type(self):
        # Create a mock configuration file with invalid 'orgs' type
        config = {
            'saml:enabled': True,
            'saml:orgs': 'string',
            'saml:secret_key': 'my_secret_key',
        }

        # Create the model
        with pytest.raises(Exception):
            model = SamlConfig()
