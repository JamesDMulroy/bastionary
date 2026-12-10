# -*- coding: utf-8

import pytest
import uuid

from services import auth_hooks

class TestImpersonationSessionRevocation:
    def test_happy_path(self):
        auth_hooks.impersonate_user('alice')
        auth_hooks.revocation_required.assert_called_once_with('alice')
        auth_hooks.revocation_required.assert_called_with('other', 'alice')

    def test_revocation_denied(self):
        auth_hooks.impersonate_user('other')
        auth_hooks.revocation_required.assert_called_once_with('other')
        with pytest.raises(auth_hooks.ImpersonationRevocationDenied):
            auth_hooks.revocation_required('alice')
