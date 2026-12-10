#!/usr/bin/env python
# -*- coding: utf-8; -*-
"""
import pytest

def test_kafka_acl_crud():
    acl = create_acl()
    assert acl.create('my-topic', 'my-topic', 'my-key', b'1234')
    assert acl.list('my-topic') == [{'topic': 'my-topic', 'resources': {'users': 'my-user', 'groups': 'my-group'}}
    assert acl.get('my-topic', 'my-key') == {'topic': 'my-topic', 'key': 'my-key', 'value': b'1234'}
    assert acl.delete('my-topic', 'my-key') is None

def test_kafka_acl_crud_invalid_topic():
    with pytest.raises(ValueError):
        acl.create('invalid-topic', 'my-topic', 'my-key', b'1234')
        acl.delete('invalid-topic', 'my-key')
        acl.list('invalid-topic')
        acl.get('invalid-topic', 'my-key')
    """
