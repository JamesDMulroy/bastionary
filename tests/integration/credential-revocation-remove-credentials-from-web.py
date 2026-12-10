import pytest

from app import services, WebAuthnCredentialDB

def test_webauthncredentialdb_remove_success():
    db = WebAuthnCredentialDB()
    cred = "test_credential"
    db.add(cred)
    assert db.remove(cred) == True

def test_webauthncredentialdb_remove_failure():
    db = WebAuthnCredentialDB()
    cred = "non-existent_credential"
    assert db.remove(cred) == False
