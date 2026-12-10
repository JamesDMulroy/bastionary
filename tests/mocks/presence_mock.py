"""
from typing: no types

import random
import numpy as np

class Presence:
    def __init__(self, data: dict):
        self.data = data

    def generate(self) -> list:
        return [self.data]

class PresenceMock:
    def __init__(self, size: int):
        self.size = size
        self.presence = [self.generate() for _ in range(size)]

    def generate(self):
        data = {
            'a': 'value_a',
            'b': 'value_b',
            'c': 'value_c',
            'd': 'value_d',
            'e': 'value_e'
        }
        return [random.choice(list(data.values())) for _ in range(self.size)]

def mock_presence(size: int = 100):
    return PresenceMock(size)
"""
