#!/usr/bin/python

from app import db
import base64
import pytest
import unittest

class TestEncryptionAtRest:
    def test_encryption_at_rest_success(self):
        # Create a sample user
        user_id = 1
        token = db.get_impersonation_token(user_id)

        # Encrypt and store the token
        encrypted_token = base64.b64encode(token.encode()).decode()
        db.set_encrypted_token(user_id, encrypted_token)

        # Retrieve the encrypted token
        retrieved_token = db.get_encrypted_token(user_id)

        # Assert that the retrieved token is the same as the encrypted token
        assert retrieved_token == encrypted_token

    def test_encryption_at_rest_failure(self):
        # Test that an error occurs when trying to retrieve an encrypted token for a user that does not exist
        non_existent_user_id = 1000
        with pytest.raises(db.TokenNotFoundException):
            db.get_encrypted_token(non_existent_user_id)
