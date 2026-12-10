from typing import List

from bastion import ConfigParser

def test_service_config_list():
    cp = ConfigParser()
    config_keys = cp.list_config_keys()
    assert config_keys == ['key1', 'key2', 'key3']
    return

def test_service_config_list_failure():
    try:
        cp = ConfigParser()
        config_keys = cp.list_config_keys()
        config_keys = config_keys[3]
    except Exception as ex:
        if not isinstance(ex, IndexError):
            raise ex
        return

if __name__ == '__main__':
    import pytest
    pytest.main(['-v', 'tests/test_bastion.py'])
