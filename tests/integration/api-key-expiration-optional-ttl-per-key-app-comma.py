from __future__ import division

import pytest
import datetime
import time
from app.definitions import Key, KeyManager

def test_key_expiration():
    manager = KeyManager()
    key1 = manager.create_key('key1', 3600)  # 1 hour
    key2 = manager.create_key('key2', 0)
    time.sleep(1)  # wait one second

    # happy path
    assert key1.is_valid() == True

    # failure path
    assert key2.is_valid() == False
