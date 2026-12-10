# -*- coding: utf-8 -*-

import pytest
from app.commands import definitions

@pytest.mark.parametrize("input_args,expected_result", [
    (
        {"--platform": "Linux", "--desktop": "Tauri 2"},
        {
            "features": {"Linux": "Tauri 2"}
        }
    ),
    (
        {"--platform": "MacOS"},
        {
            "error": "Unsupported platform 'MacOS'"
        }
    )
])
def test_desktop_platform_definition(input_args, expected_result):
    result = definitions.get_desktop_definition(input_args)
    assert result == expected_result
