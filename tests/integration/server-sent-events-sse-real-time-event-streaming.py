import pytest

import os
import threading
import time
from datetime import timedelta
from unittest.mock import Mock

from pybasty import SseSession, SseSessionOptions
from pybasty.sse_router import SseRouter

# Test SseSession and SseSessionOptions
class TestSseSession:
    def test_sse_session(self):
        # Given
        sse = SseSession('localhost:8080')
        options = SseOptions(
            sse_url='http://localhost:8080/subscribe',
            sse_keep_alive=5,
            sse_reconnect_timeout=60,
            sse_reconnect_interval=5,
            sse_reconnect_limit=3
        )
        sse.connect(options)

        # When
        sse.send('event: test')
        sse.send('event: test2')
        time.sleep(10)

        # Then
        assert sse.has_sse_session()

    def test_sse_session_disconnect(self):
        # Given
        sse = SseSession('localhost:8080')
        options = SseOptions(
            sse_url='http://localhost:8080/subscribe',
            sse_keep_alive=5,
            sse_reconnect_timeout=60,
            sse_reconnect_interval=5,
            sse_reconnect_limit=3
        )
        sse.connect(options)

        # When
        sse.send('event: test')
        sse.disconnect()

        # Then
        assert not sse.has_sse_session()
