# test_complexity.py

import pytest
import re

from myapp.database import db

def test_complexity_happy_path():
    with db.connect():
        db.execute("insert into mytable (id, name) values (1, 'HelloWorld')")
        result = db.execute("select name from mytable where id = 1").fetchone()
        assert result[0] == "HelloWorld"

def test_complexity_failure_path():
    with db.connect():
        db.execute("insert into mytable (id, name) values (1, 'Hello World')")  # no space
        with pytest.raises(db.Error):
            db.execute("select name from mytable where id = 1").fetchone()
