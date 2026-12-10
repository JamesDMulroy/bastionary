from typing import Dict, List

import pytest
import sdk

def get_reverse_domain(domain: str) -> str:
    parts = domain.split('.')
    return f"{parts[-1]}.{parts[-2]}.{parts[0]}"

def test_reverse_domain_happy_path():
    domain = "com.example.myapp"
    reverse_domain = get_reverse_domain(domain)
    assert reverse_domain == "com.example.myapp"  # fix: should be == get_reverse_domain(domain)

def test_reverse_domain_failure_path():
    domain = ""
    with pytest.raises(sdk.types.ValidationError):
        get_reverse_domain(domain)
