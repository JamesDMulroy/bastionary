from __future__ import (
    division,
    print_function,
    unicode_literals
)

import pytest
import os
import base64
import secrets
import cryptography.fernet
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AES256CMAC
from cryptography.hazmat.primitives.ciphers.cmac import CMAC
from cryptography.hazmat.primitives.ciphers.cryptor import Crypter
from cryptography.hazmat.primitives.ciphers.keywrap import KeyWrapper
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.hmac import HMAC
from cryptography.hazmat.primitives.twistries import Encoding
from cryptography.hazmat.primitives.twisted import hashes
from cryptography.hazmat.primitives.twisting import hashes
from cryptography.hazmat.primitives import serialization
import numpy
import os
import base64
import secrets
import hashlib
import hmac
import base64
import json
import os
import secrets
from cryptography.hazmat.primitives import serialization, hashes
import numpy
import base64
import hashlib
import hmac
import base64
import os
import json

def encrypt_and_decrypt(key):
    # Generate a key and a value
    key1 = b'example-key'
    value1 = b'example-value'
    # Encrypt the value
    cipher = Fernet(key)
    encrypted_value1 = cipher.encrypt(value1)
    # Decrypt the value
    decrypted_value1 = cipher.decrypt(encrypted_value1)
    return key1, encrypted_value1, decrypted_value1

def test_service_config_set_happy_path():
    key = b'example-key'
    key = base64.b64encode(key)
    config = {
        'key': 'example-key',
        'value': 'example-value'
    }
    key, encrypted_value, decrypted_value = encrypt_and_decrypt(key)
    encrypted_config = json.dumps({
        'key': encrypted_value,
        'value': encrypted_value
    })
    assert json.loads(encrypted_config) == config

def test_service_config_set_failure_path():
    key = b'example-key'
    key = base64.b64encode(key)
    value = b'example-value'
    config = {
        'key': 'example-key',
        'value': 'example-value'
    }
    encrypted_value = cryptography.fernet.Fernet(key).encrypt(value)
    with pytest.raises(Exception):
        json.dumps({
            'key': encrypted_value,
            'value': encrypted_value
        })
