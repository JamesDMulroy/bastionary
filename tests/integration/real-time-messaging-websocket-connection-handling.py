# Importing necessary libraries
import pytest
import websockets
import json
from fastapi import FastAPI
from app import commands, definitions

# Test fixture for WebSocket connection handling
@pytest.fixture
def client():
    import asyncio
    import aiohttp
    import aiounison
    import websockets

    # Create a client to test the WebSocket connection
    async def get_client():
        async with websockets.connect(f"ws://localhost:8000/realtime") as client:
            # Send a message to the client
            await client.send("Hello, world!")
            # Receive a message from the client
            message = await client.recv()
            return message

    return get_client

# Happy-path test: Test that a real-time message is received correctly
@pytest.mark.asyncio
def test_real_time_message(client):
    # Set up the FastAPI application
    app = FastAPI()
    app.add_middleware(websockets.WebSocketMiddleware(app))
    app.add_route("/realtime", commands.real_time_handler)

    # Start the FastAPI application
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000)

    # Test that the message is received correctly
    message = await client()
    assert message == "Hello, world!"

# Failure-path test: Test that a WebSocket connection fails due to invalid message
@pytest.mark.asyncio
def test_real_time_message_failure(client):
    # Set up the FastAPI application
    app = FastAPI()
    app.add_middleware(websockets.WebSocketMiddleware(app))
    app.add_route("/realtime", commands.real_time_handler)

    # Start the FastAPI application
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000)

    # Test that the connection fails due to an invalid message
    with pytest.raises(websockets.InvalidMessageException):
        await client.send("Invalid message")
