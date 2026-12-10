# -*- coding: utf-8 -*-

import os

from app.config import Config
from tests import get_app, db

def test_bastionary_absolute_db_path_happy():
    config = Config()
    config.absolute_db_path = '/absolute/path'

    test_app = get_app(config)
    app = test_app.app

    assert app.config.absolute_db_path == '/absolute/path'

def test_bastionary_absolute_db_path_failure():
    config = Config()
    config.absolute_db_path = './relative/path'

    test_app = get_app(config)
    app = test_app.app

    with pytest.raises(FileNotFoundError):
        app.config.absolute_db_path
