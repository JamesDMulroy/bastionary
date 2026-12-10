#!/usr/bin/env python
# test_app_commands_machine_to_machine_auth.py

import pytest
from app.commands.definitions import (
    AppDefinition, MachineDefinition, AuthDefinition, CommandDefinition
)

def test_auth_machine_to_machine_happy_path():
    app1 = AppDefinition(
        name='my_app1',
        auth=AuthDefinition(
            type='machine_to_machine',
            key='my_key1',
            account='my_account1'
        )
    )
    app2 = AppDefinition(
        name='my_app2',
        auth=AuthDefinition(
            type='machine_to_machine',
            key='my_key2',
            account='my_account2'
        )
    )
    command = CommandDefinition(
        name='my_command',
        apps=[app1, app2]
    )
    assert command.auths['machine_to_machine'] == [
        AuthDefinition(
            type='machine_to_machine',
            key='my_key1',
            account='my_account1'
        ),
        AuthDefinition(
            type='machine_to_machine',
            key='my_key2',
            account='my_account2'
        )
    ]

def test_auth_machine_to_machine_missing_apps_fails():
    command = CommandDefinition(
        name='my_command',
        apps=[]
    )
    with pytest.raises(KeyError):
        command.auths['machine_to_machine']
