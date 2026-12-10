from __future__ import absolute_import, division, print_function

from vpn_detection import detect_vpn

def test_vpn_detection_happy_path():
    input = {"user_id": "12345", "ip_address": "192.0.2.1"}
    result = detect_vpn(input)
    assert result == {"is_vpn": False, "risk_score": 0.0}

def test_vpn_detection_edge_case_empty_input():
    input = {}
    result = detect_vpn(input)
    assert result == {"is_vpn": False, "risk_score": 0.0}

def test_vpn_detection_edge_case_missing_input_field():
    input = {"user_id": "12345"}
    result = detect_vpn(input)
    assert result == {"is_vpn": False, "risk_score": 0.0}
