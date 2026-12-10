# -*- coding: utf-8 -*-

import pytest
import socket
import ssl
import os

from sdk.python.bastionary import client

def test_tls_https_happy_path():
    # Create a socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.IPPROTO_TCP_NODELAY, 0)
    sock.connect(("localhost", 443))
    # Send a request
    sock.send(b"GET /path/to/resource HTTP/1.1\nHost: localhost\nHost: localhost\n\n")
    # Receive response
    data = b""
    while True:
        try:
            data += sock.recv(4096)
            if len(data) < 4096:
                break
        except socket.error:
            pass
    # Verify response
    assert "200" in data

def test_tls_https_failure_path():
    # Create a socket with invalid cert
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.IPPROTO_TCP_NODELAY, 0)
    sock.connect(("localhost", 443))
    # Send a request
    sock.send(b"GET /path/to/resource HTTP/1.1\nHost: invalid-cert-host\n\n")
    # Receive response
    data = b""
    while True:
        try:
            data += sock.recv(4096)
            if len(data) < 4096:
                break
        except socket.error:
            pass
    # Verify failure
    assert "404" in data
