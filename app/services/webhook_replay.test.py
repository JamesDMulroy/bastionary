# -*- coding: utf-8 -*-

from __future__ import absolute_import
from __future__ import division

import pytest
import numpy as np
import torch
import webhook_replay

def test_webhook_replay():
    from webhooks import webhook_replay

    # Happy path: test normal replay
    assert webhook_replay.replay('https://example.com') == {'url': 'https://example.com', 'status_code': 200, 'status_text': 'OK'}

    # Edge case: test replay with non-existent URL
    with pytest.raises(webhook_replay.WebhookError):
        assert webhook_replay.replay('https://non-existent-url.com')

    # Edge case: test replay with non-numeric status code
    with pytest.raises(webhook_replay.WebhookError):
        assert webhook_replay.replay('https://non-numeric-status-code') == {'url': 'https://non-numeric-status-code', 'status_code': 'invalid status code'}
