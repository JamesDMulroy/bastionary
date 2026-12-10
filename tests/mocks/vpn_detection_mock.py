# -*- coding: utf-8 -*-
"""
Module: vpn_detection
"""
from collections import namedtuple
import numpy as np

def create_vpn_connection_request_payload():
    return {
        "id": 123,
        "timestamp": np.random.randint(1, 10000),
        "ip": "192.0.2.1",
        "port": 8080,
        "username": "user1",
        "password": "password1",
        "protocol": "tcp",
        "country": "US",
        "city": "New York",
        "region": "NY",
        "organization": "Company1",
        "latitude": 40.7,
        "longitude": 74.0,
        "altitude": 0,
        "accuracy": 5.5,
        "address": "123 Main St",
        "ip_type": "ipv4"
    }

def create_vpn_connection_response_packet():
    payload = create_vpn_connection_request_payload()
    # add some extra information that a server response might provide
    payload["server_timestamp"] = np.random.randint(10000, 20000)
    payload["server_id"] = 12345
    return payload

def create_bastionary_vpn_packet():
    return create_vpn_connection_response_packet()

def create_bastionary_vpn_packets(num_packets):
    packets = [create_bastionary_vpn_packet() for _ in range(num_packets)]
    # add some randomness to the packets
    for i, packet in enumerate(packets):
        packet["timestamp"] += i * 10
    return packets
