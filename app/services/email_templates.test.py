# -*- coding: utf-8 -*-

import os
import sys
import pytest

from . import common
from . import email_templates

def test_get_email_template():
    def mock_get_templates():
        return {
            'hello': 'Hello, world!',
            'goodbye': 'See you later, friend.'
        }

    def mock_get_env_var(var_name):
        return 'value'

    with common.MockedContextManager() as cm:
        cm.register('EMAIL_TEMPLATES', mock_get_templates)
        cm.register('HOME', '/tmp')

        templates = email_templates.get_templates()
        assert templates == {'hello': 'Hello, world!', 'goodbye': 'See you later, friend.'}

        # Test edge case: templates not registered
        assert email_templates.get_templates() == {}

        # Test edge case: invalid template
        assert email_templates.get_template('non-existent') is None

def test_get_email_template_with_env_var():
    def mock_get_env_var(var_name):
        return 'value'

    with common.MockedContextManager() as cm:
        cm.register('EMAIL_TEMPLATES', {'hello': 'Hello, world!'})
        cm.register('HOME', '/tmp')
        cm.register('EMAIL_TEMPLATES_VAR', 'hello')

        templates = email_templates.get_templates()
        assert templates == {'hello': 'Hello, world!'}
        assert templates['EMAIL_TEMPLATES_VAR'] == 'value'

        # Test edge case: env var not defined
        assert email_templates.get_template('non-existent') is None
