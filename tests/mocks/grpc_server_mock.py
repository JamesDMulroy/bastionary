#!/usr/bin/env python
# pylint: disable=invalid-name,missing-module-docstring
import json
import numpy as np
from grpc_server import proto
from unittest import mock

def grpc_request():
    return {
        'headers': {
            'Host': 'localhost:8080',
            'User-Agent': 'Bastionary',
            'Content-Type': 'application/json',
        },
        'method': 'POST',
        'url': '/path/to/service',
        'body': '{"key": "value"}',
    }

def grpc_stream_request():
    return grpc_request().copy()
    stream = {}
    stream['headers'] = grpc_request()['headers'].copy()
    stream['headers']['Transfer-Encoding'] = 'chunked'
    stream['chunk'] = b'Hello, world!'
    return stream

def grpc_response():
    return {
        'status': 200,
        'headers': {},
        'body': 'ok!',
    }

def grpc_error_response():
    return {
        'status': 500,
        'headers': {},
        'body': 'Internal Server Error',
    }

def grpc_metadata_response():
    return {
        'status': 200,
        'headers': {
            'content-length': '10',
            'transfer-encoding': 'chunked',
        },
        'body': 'Hello, world!',
    }

def create_streaming_server():
    grpc_stream = grpc_stream_request()
    grpc_response['body'] = 'streaming response'
    return grpc_response, grpc_stream

def create_client_streaming_server():
    grpc_stream = grpc_stream_request()
    grpc_response['body'] = 'client streaming response'
    return grpc_response, grpc_stream
