# -*- coding: utf-8 -*-

import pytest
import os
import subprocess
from unittest.mock import Mock

def test_recover_code_generate_hex_codes(happy_path):
    mock_get_codes = Mock()
    mock_get_codes.return_value = {
        '0x123456': 'code1',
        '0x234567': 'code2',
        '0x345678': 'code3',
        '0x456789': 'code4',
        '0x56789a': 'code5',
        '0x6789ab': 'code6',
        '0x789abc': 'code7',
        '0x89abcd': 'code8',
        '0x9abcde': 'code9',
        '0xa0bcede': 'code10'
    }

    from app.commands.definitions import get_codes
    get_codes = Mock()
    get_codes.return_to_value = mock_get_codes

    from app.commands.recovery import Recovery
    recovery = Recovery(get_codes)

    recovery.generate_code('123456', 4)
    assert recovery.mfa_verify == {
        'code1', 'code2', 'code3', 'code4'
    }

    assert mock_get_codes.call_count == 4

    with pytest.raises(ValueError):
        recovery.generate_code('123456', 5)

def test_recover_code_generate_hex_codes_failure_path():
    mock_get_codes = Mock()
    mock_get_codes.return_value = {
        '0x123456': 'code1',
        '0x234567': 'code2',
        '0x345678': 'code3',
        '0x456789': 'code4',
        '0x56789a': 'code5',
        '0x6789ab': 'code6',
        '0x789abc': 'code7',
        '0x89abcd': 'code8',
        '0x9abcde': 'code9'
    }

    from app.commands.definitions import get_codes
    get_codes = Mock()
    get_codes.return_to_value = mock_get_codes

    from app.commands.recovery import Recovery
    recovery = Recovery(get_codes)

    with pytest.raises(KeyError):
        recovery.generate_code('123456', 5)
