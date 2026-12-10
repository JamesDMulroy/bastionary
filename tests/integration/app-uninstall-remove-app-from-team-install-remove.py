# -*- coding: utf-8 -*-

import os
import pytest
from bastion import commands

@pytest.mark.parametrize("test_input,expected_output", [
    ("INSTALL.REMOVE,team1,app1,0,0,0,0,0,0",
     "App team1 removed successfully"),
    ("INSTALL.REMOVE,team2,app1,0,0,0,0,0,0",
     "App team1 not found"),
])
def test_app_remove(app, capsys, capsys_w, capsys_c, capsys_r):
    # Arrange
    team1 = "team1"
    team1_dir = f"teams/{team1}"
    app1 = "app1"
    app1_dir = f"teams/{team1}/apps/{app1}"

    # Act
    output = capsys_c.capture_stdout(
        f"""
        export BASTION_LOG_LEVEL=DEBUG
        export BASTION_LOG_FORMAT="json"
        export BASTION_LOG_FILE="test_log.log"
        export BASTION_LOG_FILE_MAX_SIZE="10M"
        export BASTION_DEBUG=true
        export BASTION_DEBUG_LEVEL=DEBUG

        {app} install --team={team1} --app={app1}
        {app} install --team={team1} --app={app1}

        {app} uninstall --team={team1} --app={app1}
        """
    )
    output = capsys_r.read()

    # Assert
    expected_output = f"App {app1} removed successfully"
    assert f"App {app1} removed successfully" in output
    expected_output = f"team {team1} not found"
    assert f"team {team1} not found" in output
