# -*- coding: utf-8 -*-

import pytest
import json
import requests
from bastion import blocklist, db

def test_ip_blocklisting_success(db):
    # Create a new blocklist item
    blocklist_item = db.insert_blocklist_item("192.0.2.1", "Reason for blocklist")
    # Try accessing blocked IP
    response = requests.get("http://192.0.2.1:8080/protected")
    assert response.status_code == 403
    # Check that blocklist item exists in db
    assert db.get_blocklist_item("192.0.2.1") is not None

def test_ip_blocklisting_failure(db):
    # Try accessing blocked IP without blocklist item in db
    response = requests.get("http://192.0.2.1:8080/protected")
    assert response.status_code == 200
