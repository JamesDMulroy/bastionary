# -*- coding: utf-8 -*-

import random

def generate_fga_service_response():
    return {
        "data": {
            "id": "123",
            "type": "fga-service",
            "version": "1.0.0"
        }
    }

def generate_fga_service_request():
    return {
        "id": "123",
        "data": {
            "type": "fga-service"
        },
        "timestamp": random.randint(1, 1000)
    }
