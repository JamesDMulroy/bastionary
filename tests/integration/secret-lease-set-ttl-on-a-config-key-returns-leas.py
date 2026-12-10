import pytest
import os
import time
from bastion import definitions
from testutils import run_with_timeout

def test_secret_lease():
    config = {
        'secret_key': 'my_secret_key',
        'lease': {
            'secret_key': 'my_secret_key',
            'ttl': 1  # 1 second TTL for testing
        }
    }

    definitions.set_config_value('secret_key', 'my_secret_key', 'lease')
    definitions.set_config_value('lease.secret_key', 'my_secret_key', 'lease')

    result = definitions.get_lease('my_secret_key')
    assert result == 'lease_secret'

    # wait for 2 seconds
    time.sleep(2)

    result = definitions.get_lease('my_secret_key')
    assert result == 'LEASE_EXPIRED'

def test_secret_lease_no_ttl():
    config = {
        'secret_key': 'my_secret_key',
        'lease': {
            'secret_key': 'my_secret_key'
        }
    }

    definitions.set_config_value('secret_key', 'my_secret_key', 'lease')
    definitions.set_config_value('lease.secret_key', 'my_secret_key', 'lease')

    result = definitions.get_lease('my_secret_key')
    assert result == 'lease_secret'
