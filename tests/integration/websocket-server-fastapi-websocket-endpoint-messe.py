"""tests/test_fastapi_ws_endpoints.py"""
from __future__ import print_function
import pytest
from fastapi import FastAPI
from fastapi import WebSocket, Connection
from tests.utils import run_with_test_client

def test_fastapi_ws_happy_path():
    app = FastAPI()
    app.add_middleware(
        middlewares=[
            "fastapi_wtf.routers.messenger_ws:WSHandler",
        ]
    )
    app.add_middleware(
        'fastapi_wtf.middlewares:Middleware'
    )
    with run_with_test_client(app) as client:
        ws = WebSocket("localhost:8000", "ws://localhost:8000", "echo")
        response = client.subscribe(ws, "/echo")
        assert response.status_code == 200
        response = client.send_message(ws, "Hello, world!")
        assert response.status_code == 200
        response = client.close_connection(ws)
        assert response.status_code == 1000  # Code for 'Connection closed'

def test_fastapi_ws_connection_lost():
    app = FastAPI()
    app.add_middleware(
        middlewares=[
            "fastapi_wtf.routers.messenger_ws:WSHandler",
        ]
    )
    app.add_middleware(
        'fastapi_wtf.middlewares:Middleware'
    )
    with run_with_test_client(app) as client:
        ws = WebSocket("localhost:8000", "ws://localhost:8000", "echo")
        response = client.subscribe(ws, "/echo")
        assert response.status_code == 200
        # Intentionally trigger disconnection on the client side
        response = client.close_connection(ws)
        assert response.status_code == 200
        # Client will still be connected
        response = client.send_message(ws, "Hello, world!")
        # Connection still closed on client side
        assert response.status_code == 1000
