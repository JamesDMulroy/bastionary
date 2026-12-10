# -*- coding: utf-8 -*-

import os
import pytest
from sdk import commands

def test_create_network(tmpdir):
    # Create a test directory
    test_dir = tmpdir

    # Run the create command
    result = commands.create(test_dir)

    # Check the result
    assert result.success
    assert result.stdout

    # Check the network namespace creation
    network_path = os.path.join(test_dir, 'netns')
    assert os.path.exists(network_path)

def test_create_network_invalid_input():
    # Test that the command returns an error code when given an invalid input
    result = commands.create('/non/existing/directory')
    assert not result.success
