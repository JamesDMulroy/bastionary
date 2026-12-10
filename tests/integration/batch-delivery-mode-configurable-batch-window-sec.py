#!/usr/bin/env python
# from __future__ import print_function
# import logging
# import os
# import re
# import time
# import unittest
# import numpy as np
# import requests
# from app import services
# from app import utils
# from app.config import settings
# from app.webhooks import WebAuthNService

from test_webauthn import WebAuthNServiceTestCase
from scripts import settings

class TestWebAuthNServiceWebhooksBatchDeliveryMode(WebAuthNServiceTestCase):

    def test_webauthn_service_webhooks_batch_delivery_mode(self):
        # Set a batch window in seconds
        settings.BATCH_WINDOW_SECONDS = 5
        # Simulate a batch delivery mode
        self.service.set_batch_delivery_mode(True)
        # Simulate a batch delivery
        batch_delivery = self.service.batch_delivery()
        # Assert we're in batch delivery mode
        self.assertTrue(batch_delivery['delivery_mode'])
        self.assertEqual(batch_delivery['next_batch_delivery_time'], 5)
        self.assertEqual(batch_delivery['batch_window_seconds'], 5)

    def test_webauthn_service_webhooks_batch_delivery_mode_failure(self):
        # Set a batch window to 0, causing a failure
        settings.BATCH_WINDOW_SECONDS = 0
        # Simulate a batch delivery mode, which will fail
        with self.assertRaises(Exception) as e:
            self.service.set_batch_delivery_mode(True)
            self.service.batch_delivery()
