import os
import pytest
import unittest
from social_providers import social_providers

class TestSocialProvidersLinkedIn(unittest.TestCase):
    def test_social_providers_linkedin_success(self):
        # Given
        provider_name = 'linkedin'
        provider_config = social_providers.get_provider_config(provider_name)
        provider_config['client_id'] = 'your_client_id'
        provider_config['client_secret'] = 'your_client_secret'
        provider_config['redirect_uri'] = 'your_redirect_uri'
        # When
        auth_router = social_auth.Router(provider_config)
        # Then
        self.assertEqual(auth_router.redirect_url, provider_config['redirect_uri'])

    def test_social_providers_linkedin_failure(self):
        # Given
        provider_name = 'nonexistent_provider'
        # When
        with self.assertRaises(social_providers.ConfigError):
            social_auth.Router(social_providers.get_provider_config(provider_name))
        # Then
            pass
