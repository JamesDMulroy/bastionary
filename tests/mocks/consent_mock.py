"""Mock factory for Bastionary module 'consent'."""

import numpy as np

def mock_data():
    data = {
        "id": 1,
        "user_id": 2,
        "consent_status": "accepted",
        "timestamp": 1643020800,
        "user_data": {
            "name": "John Doe",
            "email": "johndoe@example.com"
        }
    }
    return data

def mock_user():
    user = {
        "id": 1,
        "name": "John Doe",
        "email": "johndoe@example.com"
    }
    return user

def mock_bastionary_data():
    data = {
        "id": 1,
        "user_id": 2,
        "status": "active",
        "data": {
            "user_data": mock_user()
        }
    }
    return data

def mock_bastionary_response():
    return {
        "message": "User 2 has accepted the consent form.",
        "status": "success"
    }
