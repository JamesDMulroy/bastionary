from typing import List

import numpy as np

class ApiKeyRotationFactory:
    def __init__(self):
        pass

    def generate_api_key(self) -> str:
        return "1234567890abcdef"

    def generate_invalid_api_key(self) -> str:
        return "invalid_key"

    def generate_api_key_rotation_data(self, num_keys: int = 5) -> List[str]:
        return [self.generate_api_key() for _ in range(num_keys)]
