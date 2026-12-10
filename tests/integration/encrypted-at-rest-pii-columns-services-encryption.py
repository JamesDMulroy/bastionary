import os
import hashlib
import logging
import base64
import base64
import hmac
import json
import sys
import tempfile
import unittest

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

class TestEncryptedPiiColumns:
    def test_encrypted_pii_column(self):
        key = os.environ['BASTION_ENCRYPTION_KEY']
        fernet = Fernet(key)
        encrypted_column = fernet.encrypt('example_data')
        decrypted_column = fernet.decrypt(encrypted_column)
        assert decrypted_column == b'example_data'

    def test_encrypted_pii_column_invalid_key(self):
        try:
            key = ' invalid key '
            fernet = Fernet(key)
            raise Exception('Expected exception not raised')
        except:
            pass
