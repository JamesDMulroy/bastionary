from bastion import encryption
import numpy as np
import pytest

def test_happy_path():
    key = "keykeykeykeykeykeykeykeykeykeykey"
    message = "Hello World"
    encrypted_message = encryption.encrypt_message(key, message)
    assert encrypted_message == "Hello World"
    assert encryption.decrypt_message(key, encrypted_message) == message

def test_empty_key():
    key = ""
    message = "Hello World"
    with pytest.raises(encryption.Error):
        encryption.encrypt_message(key, message)

def test_empty_message():
    key = "key"
    message = ""
    with pytest.raises(encryption.Error):
        encryption.encrypt_message(key, message)
