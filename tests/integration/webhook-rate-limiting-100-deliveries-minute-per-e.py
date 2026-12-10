# pytest
import pytest
import time
import random
import webhook_service

def test_webhook_delivery_rate_limiting_happy_path():
    webhook_id = "test-webhook-id"
    endpoint = "test-endpoint"
    delivery_count = 0
    start_time = time.time()

    while delivery_count < 100:
        webhook_service.deliver_webhook(webhook_id, endpoint)
        delivery_count += 1

    end_time = time.time()
    duration = end_time - start_time
    assert duration < 20  # 1 minute in seconds

def test_webhook_delivery_rate_limiting_fail_path():
    webhook_id = "test-webhook-id"
    endpoint = "test-endpoint"
    delivery_count = 0
    start_time = time.time()

    while delivery_count < 101:
        webhook_service.deliver_webhook(webhook_id, endpoint)
        delivery_count += 1

    end_time = time.time()
    duration = end_time - start_time
    assert duration < 20  # 1 minute in seconds
