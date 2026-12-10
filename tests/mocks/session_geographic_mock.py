"""Mock factory for session_geographic module."""

import unittest
import json
import datetime
import random

def generate_fixtures():
    fixtures = {
        "get_geographic_session_by_id": [
            {
                "id": 1,
                "location": "New York",
                "country": "USA"
            },
            {
                "id": 2,
                "location": "Tokyo",
                "country": "Japan"
            },
            {
                "id": 3,
                "location": "London",
                "country": "UK"
            }
        ],
        "get_geographic_session_list": [
            {
                "id": 1,
                "location": "New York",
                "country": "USA"
            },
            {
                "id": 2,
                "location": "Tokyo",
                "country": "Japan"
            },
            {
                "id": 3,
                "location": "London",
                "country": "UK"
            }
        ],
        "get_geographic_sessions_by_status": [
            {
                "id": 1,
                "location": "New York",
                "status": "active"
            },
            {
                "id": 2,
                "location": "Tokyo",
                "status": "inactive"
            },
            {
                "id": 3,
                "location": "London",
                "status": "active"
            }
        ]
    }
    return fixtures

def generate_random_geographic_session():
    random.seed(42)
    session = {
        "id": random.randint(0, 100),
        "location": random.choice(["New York", "Tokyo", "London", "Paris", "Berlin"]),
        "country": random.choice(["USA", "Japan", "UK", "France", "Germany"]),
        "status": random.choice(["active", "inactive"])
    }
    return json.dumps(session, indent=4)
