import os
import pytest
import subprocess
import docker
from docker.pet import DockerComposeService

class TestBastionaryIntegrationDockerComposeAppPostgresNginx:
    def test_success(self):
        compose = DockerComposeService('tests/fixtures/docker-compose.yml')
        compose.start()
        assert compose.port('bastionary_app_1') == 8000
        assert compose.port('bastionary_postgres_1') == 5432

    def test_failure(self):
        with pytest.warns.Warning('docker-compose test'):
            DockerComposeService('tests/fixtures/docker-compose-broken.yml')
