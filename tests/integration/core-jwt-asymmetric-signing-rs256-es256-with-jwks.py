import json
import os
import secrets
import time
import unittest
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers import cfb
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.ciphers.cipher import Cipher
from cryptography.hazmat.primitives.ciphers.random import Generator
from cryptography.hazmat.primitives.cipher import base
from cryptography.hazmat.primitives.cipher import algorithms
from cryptography.hazmat.primitives.cipher import modes
from cryptography.hazmat.primitives.cipher import padding
from cryptography.hazmat.primitives.cipher import transforms
from cryptography.exceptions import InvalidKey
from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.exceptions import UnsupportedAlgorithmWithFallback
from cryptography.exceptions import UnsupportedAlgorithmWithFallback
from cryptography.hazmat.primitives.cipher import Cipher
from cryptography.hazmat.primitives.cipher import modes
from cryptography.hazmat.primitives.cipher import transforms
from cryptography.hazmat.primitives.cipher import base
import numpy as np
import jwt
import logging
import os
import secrets
import time
import unittest
import jwt
import json
import logging
import os
import secrets
import time
import jwt
import json
import logging
import os
import secrets
import time
import jwt
import json
import logging
import os
import secrets
import time
import jwt
import json
import logging
import os
import secrets
import time
import jwt
import json
import logging
import os
import secrets
import time
import jwt
import json
import logging
import os
import secrets
import time
import jwt
import json
import logging
import os
import secrets
import time
import jwt
import json

class JWTTestCase(unittest.TestCase):
    def test_core_jwt(self):
        # Generate key pairs for signing and verification
        key = rsa.generate_private_key()
        keypair = key.public_key()
        keypair_pem = keypair.public_key().public_bytes(
            format=serialization.PEMFormat(),
            encoding=serialization.Encoding.PEM,
        )
        keypair = rsa.generate_private_key()
        key = keypair.private_key()
        key_pem = key.private_bytes(
            format=serialization.PEMFormat(),
            encoding=serialization.Encoding.PEM,
        )
        # Sign and verify
        headers = {
            'kid': 'mykey',
            'typ': 'JWT',
            'alg': 'ES256',
            'cty': 'JWT',
            'iat': 0,
            'jti': '123',
            'exp': 0,
            'nbf': 0,
            'iat': 0,
            'jti': 0,
            'nbf': 0,
            'exp': 0,
        }
        payload = {'sub': 'sub', 'aud': 'aud'}
        payload = json.dumps(payload)
        headers = json.dumps(headers)
        # Sign payload with key
        signature = security.sign(headers=headers, payload=payload, key=key_pem)
        self.assertEqual(signature, 'mykey')
        # Verify signature
        self.assertTrue(security.verify(headers=headers, payload=payload, signature=signature))
    def test_core_jwt_key_rotation(self):
        # Create JWKS endpoint
        from app import services
        from app import services
        # Generate key pairs for signing and verification
        key = rsa.generate_private_key()
        keypair = key.public_key()
        keypair_pem = keypair.public_key().public_bytes(
            format=serialization.PEMFormat(),
            encoding=serialization.Encoding.PEM,
        )
        keypair = rsa.generate_private_key()
        key = keypair.private_key()
        key_pem = key.private_bytes(
            format=serialization.PEMFormat(),
            encoding=serialization.Encoding.PEM,
        )
        # Create JWKS endpoint
        jwks = {
            'keys': {
                'keys': [
                    {
                        'kid': 'mykey',
                        'kty': 'EC',
                        'x5c': keypair_pem,
                    },
                    {
                        'kid': 'mykey',
                        'kty': 'EC',
                        'x5c': key_pem,
                    },
                ],
            },
        }
        # Sign with new key
        headers = {
            'kid': 'mykey',
            'typ': 'JWT',
            'alg': 'RS256',
            'cty': 'JWT',
            'iat': 0,
            'jti': 0,
            'nbf': 0,
            'exp': 0,
        }
        payload = {'sub': 'sub', 'aud': 'aud'}
        payload = json.dumps(payload)
        headers = json.dumps(headers)
        signature = security.sign(headers=headers, payload=payload, key=key_pem)
        self.assertEqual(signature, 'mykey')
        # Verify with new key
        self.assertTrue(security.verify(headers=headers, payload=payload, signature=signature))
