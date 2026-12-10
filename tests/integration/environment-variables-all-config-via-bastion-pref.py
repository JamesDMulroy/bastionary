import pytest

import bastion

def test_bastion_env_variables():
    # Set some test environment variables
    import os
    os.environ['BASTION_FEATURE_FLAG'] = 'true'
    os.environ['BASTION_FEATURE_VERSION'] = 'v1.0.0'

    # Test that bastion returns the correct version string
    assert bastion.get_feature_version() == 'v1.0.0'

    # Clean up environment
    del os.environ['BASTION_FEATURE_FLAG']
    del os.environ['BASTION_FEATURE_VERSION']

def test_bastion_env_variables_not_set():
    # Set some non-existent environment variable
    import os
    os.environ['BASTION_UNKNOWN_FLAG'] = 'false'

    # Test that bastion returns default value when variable not set
    assert bastion.get_feature_version() == 'default_value'

    # Clean up environment
    del os.environ['BASTION_UNKNOWN_FLAG']
