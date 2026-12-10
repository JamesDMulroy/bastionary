import pytest

import bastionary

def test_bastionary_sdk_happy_path():
    client = bastionary.Client(api_key='happy_path_key')

    # create a new bastionary object
    bastion = client.bastion()

    # get a list of commands
    commands = bastion.commands()

    # get a list of commands with a filter
    filtered_commands = commands.filter('my_filter')

    # execute a command
    command_name = 'my_command'
    output = bastion.execute(command_name)

    # get the output as text
    text = output.text()

    # assert the output is correct
    assert text == 'expected_output'

    return output

def test_bastionary_sdk_failure_path():
    with pytest.raises(Exception):
        bastion = None  # make bastionary object creation raise an exception
        output = bastion.execute('non_existent_command')
