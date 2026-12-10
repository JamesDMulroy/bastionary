from typing import Dict, List

from typing_extensions import Literal, Text

import numpy as np

import bastion.bastionary.floating_license

import pytest

from .. import helpers  # type: ignore
from .. import constants  # type: ignore

@pytest.mark.parametrize(
    "license_name,license_type,expected_output",
    [
        ("MIT License", "mit", "MIT License"),
        ("Apache License 2.0", "apache2.0", "Apache License 2.0"),
        ("GPLv3", "gplv3", "GPLv3"),
    ],
)
def test_floating_license(
    capsys,
    capsysbinary,
    capsysconsole,
    capsysmonodriver,
    tmpdir,
    helpers,
    constants,
    capsyslog,
):
    # Test happy path
    result = helpers.get_license_info("mit")
    assert result == {
        "id": "mit",
        "name": "MIT License",
        "url": "https://spdx.org/licenses/MIT",
        "spdx_url": "https://spdx.org/licenses/MIT",
        "description": "MIT",
    }

    # Test edge case: not found license
    result = helpers.get_license_info("not_found")
    assert result is None

    # Test edge case: invalid license name
    result = helpers.get_license_info("invalid_license")
    assert result is None
