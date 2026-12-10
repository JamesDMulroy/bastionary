# -*- coding: utf-8 -*-

import pytest
from astropy.utils import Nesteds
from breasted_password_db import (
    BreachedPasswordDB,
    BreachedPasswordRecord,
    Password,
)

@pytest.fixture
def db():
    return BreachedPasswordDB()

def test_BreachedPasswordDB_happy(db):
    p = Password("test_password")
    record = BreachedPasswordRecord(p, "username", "hash")
    db.add_record(record)
    assert db.find_record("test_password") == record

def test_BreachedPasswordDB_edge_no_password(db):
    assert db.find_record("non_existent_password") is None

def test_BreachedPasswordDB_edge_no_username(db):
    p = Password("test_password")
    record = BreachedPasswordRecord(p, None, "hash")
    db.add_record(record)
    assert db.find_record("test_password") is None
