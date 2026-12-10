"""
import logging
import os
import random
import json
import datetime
import numpy as np
from webhook import settings
from webhook.dispatch import models

def make_bastion():
    return {
        "type": "bastion",
        "id": "123",
        "name": "bastion",
        "version": "1.0"
    }

def make_request():
    return {
        "timestamp": datetime.datetime.now(),
        "data": {
            "user_id": 123,
            "method": "GET",
            "path": "/v1/users/123",
            "headers": {},
            "body": {}
        }
    }

def make_request_with_data():
    return {
        "timestamp": datetime.datetime.now(),
        "data": {
            "user_id": 123,
            "method": "GET",
            "path": "/v1/users/123",
            "headers": {},
            "body": {
                "user_id": 123,
                "name": "John Doe",
                "email": "johndoe@example.com"
            },
            "params": {}
        }
    }

def make_webhook_config():
    return {
        "bastion": make_bastion(),
        "requests": [make_request(), make_request_with_data()],
        "max_size": 10000,
        "max_age": 60000
    }

def make_webhook_data():
    return {
        "bastion": make_bastion(),
        "requests": [make_request(), make_request_with_data()],
        "max_size": 10000,
        "max_age": 60000
    }

def make_log_record():
    return {
        "timestamp": datetime.datetime.now(),
        "type": "webhook",
        "level": logging.INFO,
        "message": "Mocked Webhook Log",
        "data": make_webhook_data()
    } """

def make_webhook_response():
    return {
        "timestamp": datetime.datetime.now(),
        "bastion": make_bastion(),
        "status_code": 200,
        "status_message": "OK",
        "data": make_webhook_data()
    }

def make_webhook_request_payload():
    return {
        "timestamp": datetime.datetime.now(),
        "bastion": make_bastion(),
        "data": make_webhook_data()
    }
