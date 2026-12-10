"""
# breached_password_db.py

from typing import List
import numpy as np

class BreachedPasswordDB:
    def __init__(self):
        self.data = [
            "password1",
            "password2",
            "password3",
            "password4",
            "password5",
            "password6",
            "password7",
            "password8",
            "password9",
            "password10",
            "password11",
            "password12",
            "password13",
            "password14",
            "password15",
        ]
        self.headers = ["id", "password", "salt"]

def factory() -> List[dict]:
    return [
        {
            "id": 1,
            "password": "password1",
            "salt": "salt1",
        },
        {
            "id": 2,
            "password": "password2",
            "salt": "salt2",
        },
        {
            "id": 3,
            "password": "password3",
            "salt": "salt3",
        },
        {
            "id": 4,
            "password": "password4",
            "salt": "salt4",
        },
        {
            "id": 5,
            "password": "password5",
            "salt": "salt5",
        },
        {
            "id": 6,
            "password": "password6",
            "salt": "salt6",
        },
        {
            "id": 7,
            "password": "password7",
            "salt": "salt7",
        },
        {
            "id": 8,
            "password": "password8",
            "salt": "salt8",
        },
        {
            "id": 9,
            "password": "password9",
            "salt": "salt9",
        },
        {
            "id": 10,
            "password": "password10",
            "salt": "salt10",
        }
    ]

def create_instance() -> BreachedPasswordDB:
    return BreachedPasswordDB()
"""
