# -*- coding: utf-8 -*-
# 
# Copyright (c) [year] [name]
# 
# Licensed under the [license]. See LICENSE for details.
# 
# This file is part of [project].
# 
# All rights reserved.
# 
# 3rd party imports
import pytest
import responses

# Fixtures
@pytest.fixture
def mock_request_data():
    return {'cmd': 'foo', 'args': {'foo': 'bar'}, 'kwargs': {}}

# Tests
def test_bastionary_feature():
    mock_request = mock_request_data()
    resp = responses.Response()
    with pytest.raises(Responses.NotFound):
        resp.send(mock_request)

def test_bastionary_feature_failure():
    mock_request = mock_request_data()
    resp = responses.Response()
    resp.content = "Invalid content"
    with pytest.raises(Responses.ResponseContentError):
        resp.send(mock_request)
