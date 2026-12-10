#!/usr/bin/env python
"""
Integration tests for SCIM Groups provisioning.
"""
import pytest
import json
from unittest import mock
from app import services
from app import db

@pytest.mark.use_pytest
class TestSCIMGroupsService:
    def test_crud_groups_happy_path(self):
        with mock.patch('app.services.scim.ScimService.get'):
            with mock.patch('app.services.scim.ScimService.set') as patched_set:
                with mock.patch('app.db.session'):
                    scim_groups = services.ScimService.get('users')
                    group_id = scim_groups['groups'][0]['id']
                    scim_groups['groups'].remove(group_id)
                    assert patched_set.call_count == 1
                    patched_set.assert_called()
                    assert patched_set.call_args['endpoint'] == 'groups/' + group_id
                    assert patched_set.call_args['method'] == 'DELETE'
                    scim_groups = services.ScimService.get('users')
                    assert scim_groups['groups'] == scim_groups['schemas']['groups']

    def test_crud_groups_failure_path(self):
        with mock.patch('app.services.scim.ScimService.get') as patched_get:
            patched_get.side_effect = Exception('test failure')
            with mock.patch('app.services.scim.ScimService.set'):
                with mock.patch('app.db.session'):
                    scim_groups = services.ScimService.get('users')
                    assert scim_groups == {'status': 'error', 'message': 'test failure'}
