# -*- coding: utf-8 -*-

import pytest
from unittest import mock

from bastion import commands
from bastion import definitions

class TestDefinitions:
    def test_definitions_success(self):
        mock_auth = mock.Mock()
        mock_auth.authenticate.return_value = {
            'user': 'john',
            'domain': 'example.com'
        }
        result = commands.enterprise_sso(mock_auth)
        assert result == {
            'user': 'john',
            'domain': 'example.com'
        }

    def test_definitions_invalid_input(self):
        mock_auth = mock.Mock()
        mock_auth.authenticate.return_value = None
        with pytest.raises(definitions.DefinitionsError):
            commands.enterprise_sso(mock_auth)
