# -*- coding: utf-8 -*-

from __future__ import division

import json
import os
import pytest
import uuid

class DiscoverableCredential(object):
    def __init__(self, credential_name, credential_type, value):
        self.credential_name = credential_name
        self.credential_type = credential_type
        self.value = value

def mock_discoverable_credential():
    # Mocking a single discoverable credential

    credential_name = "mock_credential"
    credential_type = "mock_credential_type"
    value = "mock_credential_value"
    return DiscoverableCredential(credential_name, credential_type, value)

def mock_discoverable_credentials():
    # Mocking a list of discoverable credentials

    return [
        DiscoverableCredential("credential1", "credential_type1", "value1"),
        DiscoverableCredential("credential2", "credential_type2", "value2"),
        DiscoverableCredential("credential3", "credential_type3", "value3")
    ]
