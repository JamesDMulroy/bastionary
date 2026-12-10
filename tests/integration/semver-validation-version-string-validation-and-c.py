# -*- coding: utf-8 -*-

import pytest
import re
from pathlib import Path
from typing import Text

from alembic import Version

def assert_semver_match(vers: Text, pattern: Text) -> bool:
    return re.match(pattern, vers) is not None

def test_add_compliance_and_experiments__happy_path():
    version = "0.1.0"
    v = Version(version)
    assert(v.match("0.1.0"))
    assert(v.match("0.1.0~"))
    assert(v.match("~0.1.0"))
    assert(v.match("!0.1.0"))
    assert(~v.match("0.1.1"))
    assert(~v.match("0.1.2"))
    assert(~v.match("0.2.0"))

def test_add_compliance_and_experiments__failure_path():
    version = "0.1.0"
    v = Version(version)
    assert(~v.match("1.0.0"))
    assert(~v.match("~1.0.0"))
    assert(~v.match("!1.0.0"))
