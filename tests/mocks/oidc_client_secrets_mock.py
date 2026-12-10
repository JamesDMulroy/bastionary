# -*- coding: utf-8 -*-
"""
Mock factory for Bastionary module `oidc_client_secrets`.
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import base64
import copy
import hashlib
import logging
import os
import random
import unittest

class OidcClientSecretsMockFactory:
    def __init__(self):
        self.client_id = 'client_id'
        self.client_secret = 'client_secret'
        self.client_secret_base64 = base64.b64encode(self.client_secret.encode()).decode()

        self.client_id_hash = self._generate_client_id_hash(self.client_id)

    def _generate_client_id_hash(self, client_id):
        return base64.b64encode(hashlib.md5((str(client_id).encode()).digest()).decode())

    def get_client_secrets(self):
        return {
            'client_id': self.client_id,
            'client_secret': self.client_secret_base64,
            'client_id_hash': self.client_id_hash
        }

class OidcClientSecretsMockFactory:
    def __init__(self):
        self.client_secrets = {
            'client_id': 'client_id',
            'client_secret': 'client_secret',
            'client_id_hash': 'client_id_hash',
            'client_secret_base64': 'client_secret_base64'
        }

    def get_client_secrets(self):
        return self.client_secrets

    def get_client_secrets_dict(self):
        return {
            'client_id': self.client_secrets['client_id'],
            'client_secret': self.client_secrets['client_secret'],
            'client_id_hash': self.client_secrets['client_id_hash'],
            'client_secret_base64': self.client_secrets['client_secret_base64']
        }

def generate_random_client_id(length=32):
    return ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=length))

class OidcClientSecretsTest:
    def test_get_client_secrets(self):
        factory = OidcClientSecretsMockFactory()
        client_secrets = factory.get_client_secrets()

        self.assertEqual(client_secrets['client_id'], factory.client_id)
        self.assertEqual(client_secrets['client_secret'], factory.client_secret_base64)
        self.assertEqual(client_secrets['client_id_hash'], factory.client_id_hash)
