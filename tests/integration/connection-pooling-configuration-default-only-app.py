import pytest
from pathlib import Path
import os
import yaml

# test connection pooling

def test_default_pooling(tmp_path):
    # given
    test_dir = tmp_path / 'db_config'
    test_dir.mkdir()
    default_config_path = test_dir / 'default.yaml'
    default_config = """
        db:
            driver: 'sqlite:///test.db'
            pooling: 
                pool_size: 10
                pool_maxsize: 50
                pool_maxwait: 30
                pool_minidletime: 1
    """
    default_config.write(default_config)

    # when
    from db_admin import configure_db

    # then
    config = yaml.safe_load(default_config.read())
    conn = configure_db(config)
    assert conn != None

def test_pooling_invalid_config(tmp_path):
    test_dir = tmp_path / 'db_config'
    test_dir.mkdir()
    invalid_config_path = test_dir / 'invalid.yaml'
    invalid_config = """
        db:
            driver: 'sqlite:///test.db'
            pooling:
                pool_size: 0
                pool_maxwait: 30
    """
    invalid_config.write(invalid_config)

    # when
    from db_admin import configure_db

    # then
    with pytest.raises(Exception):
        config = yaml.safe_load(invalid_config.read())
        configure_db(config)
