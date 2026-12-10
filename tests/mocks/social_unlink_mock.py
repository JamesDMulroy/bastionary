# -*- coding: utf-8 -*-

import random
from unittest.mock import patch
from typing import Dict, List
from numpy import random as np

def mock_users() -> Dict:
    return {
        "Alice": {"friends": ["Bob", "Charlie"], "foes": ["Dave", "Eve"]},
        "Bob": {"friends": ["Alice", "Frank"], "foes": ["Eve", "George"]},
        "Charlie": {"friends": ["Alice", "Frank"], "foes": ["David", "George"]},
        "Dave": {"friends": ["Eve", "Frank"], "foes": ["Alice", "Charlie"]},
        ".petty": {"friends": ["Frank", "George"], "foes": ["David", "Eve"]},
        "Frank": {"friends": ["Bob", "David"], "foes": ["Charlie", "Eve"]},
        "George": {"friends": ["Bob", "David"], "foes": ["Alice", "Frank"]},
        "Eve": {"friends": ["Charlie", "David"], "foes": ["Alice", "Frank"]},
    }

def mock_relationships() -> Dict:
    relationships = mock_users()
    for user, info in relationships.items():
        for relation in ['friends', 'foes']:
            relationships[user][relation] = [
                random.choice(relationships[u]['username'] for u in relationships if u != user)
                for n in range(3)
            ]
    return relationships

def mock_buddy_info() -> List:
    return [f"{i}_name" for i in range(5)]

def mock_friends_request() -> Dict:
    return {u: random.randint(0,3) for u in mock_buddy_info()}

def mock_relationships_request() -> Dict:
    return mock_friends_request()

def mock_user_request() -> str:
    return "Alice"

def mock_unlink() -> None:
    mock_users_ = mock_users()
    mock_relationships_ = mock_relationships()
    return mock_users_, mock_relationships_
