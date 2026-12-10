#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
from collections import deque
from datetime import datetime
from typing import Optional, List, Dict

def mock_user(
    id: int, 
    email: str, 
    nickname: str, 
    password: str, 
    role: str, 
    profile: Optional[Dict] = None
) -> Dict:
    return {
        'id': id, 
        'email': email, 
        'nickname': nickname, 
        'password': password, 
        'role': role, 
        'profile': profile or {}
    }

def mock_user_list(users: List[Dict]) -> List[Dict]:
    return [mock_user(**u) for u in users]

def mock_bastionary_user(
    id: int, 
    username: str, 
    email: str, 
    nickname: str, 
    password: str, 
    role: str, 
    created_at: str, 
    profile: Dict = None
) -> Dict:
    return {
        'id': id, 
        'username': username, 
        'email': email, 
        'nickname': nickname, 
        'password': password, 
        'role': role, 
        'created_at': created_at, 
        'profile': profile or {}
    }

def mock_bastionary_user_list(users: List[Dict]) -> List[Dict]:
    return [mock_bastionary_user(**u) for u in users]

def mock_bastionary_user_with_token(
    user: Dict, 
    token: str, 
    expires_at: str
) -> Dict:
    return {
        'user': user, 
        'token': token, 
        'expires_at': expires_at
    }

def mock_bastionary_user_list_with_token(users: List[Dict]) -> List[Dict]:
    return [mock_bastionary_user_with_token(user, *user['token'], user['expires_at']) for user in users]

def mock_bastionary_user_list_with_profile(users: List[Dict]) -> List[Dict]:
    return [mock_bastionary_user_with_profile(user, user['profile']) for user in users]

def mock_bastionary_user_with_profile(
    user: Dict, 
    profile: Dict
) -> Dict:
    return {
        'user': user, 
        'profile': profile
    }
