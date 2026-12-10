import pytest

from integration.test_base import TestBase

class TestInstallAppToTeam(TestBase):
    def test_install_app(self):
        result = app_manager.install_app('app1', 'team1')
        assert result['status'] == 0

    def test_install_app_with_invalid_team(self):
        result = app_manager.install_app('app1', 'invalid_team')
        assert result['status'] == 1
