import pytest

from scripts.test_base import BaseTest

def test_webhooks_happy_path():
    # Mock the bastionary instance and the vercel api client
    bastionary = MockBastionary()
    vercel_api_client = MockVercelApiClient()

    # Create a new deployment
    bastionary.create_deployment(
        name='test-deployment',
        env_vars={
            'VARIABLE': 'value'
        }
    )

    # Update the bastionary env vars with the new values
    bastionary.update_env_vars('test-deployment', {
        'VARIABLE': 'new-value'
    })

    # Verify that the env vars were updated correctly
    assert bastionary.get_env_var('test-deployment', 'VARIABLE') == 'new-value'

    # Get the vercel api client
    client = bastionary.get_vercel_client()

    # Create a new build
    build_id = client.create_build(
        deployment_id=bastionary.deployment_id,
        commit_hash='abcd123',
        branch='main',
        env_vars={
            'VARIABLE': 'new-value'
        }
    )

    # Create a new release
    release_id = client.create_release(
        build_id=build_id,
        deployment_id=bastionary.deployment_id
    )

    # Get the release info
    release_info = client.get_release_info(release_id)

    # Verify that the release info is correct
    assert release_info['state'] == 'success'

def test_webhooks_failure_path():
    # Mock the bastionary instance and the vercel api client
    bastionary = MockBastionary()
    vercel_api_client = MockVercelApiClient()

    # Create a new deployment
    bastionary.create_deployment(
        name='test-deployment',
        env_vars={
            'VARIABLE': 'value'
        }
    )

    # Try to update the bastionary env vars with a non-existent deployment
    with pytest.raises(Exception):
        bastionary.update_env_vars('non-existent-deployment', {
            'VARIABLE': 'new-value'
        })

    # Verify that the exception was raised
    assert False

# Mocks
class MockBastionary:
    def __init__(self):
        self.deployment_id = '12345'
        self.env_vars = {
            'VARIABLE': 'value'
        }

    def get_env_var(self, deployment_id, var):
        return self.env_vars.get(var)

    def update_env_vars(self, deployment_id, env_vars):
        self.env_vars.update(env_vars)

    def get_vercel_client(self):
        return MockVercelApiClient()

class MockVercelApiClient:
    def create_build(self, deployment_id, commit_hash, branch, env_vars):
        return 'build-12345'

    def create_release(self, build_id, deployment_id):
        return 'release-12345'

    def get_release_info(self, release_id):
        return {'state': 'success'}
