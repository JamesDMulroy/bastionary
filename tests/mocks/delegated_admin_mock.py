# -*- coding: utf-8 -*-
import numpy as np
from typing import List

class MockFactory:
    def __init__(self):
        pass

    def get_data(self) -> List[np.ndarray]:
        np.random.seed(42)
        rows = 100
        cols = 10
        data = np.random.rand(rows, cols)
        return data

    def get_labels(self) -> List[int]:
        return [1] * 100

    def get_features(self) -> List[np.ndarray]:
        return [np.random.rand(10) for _ in range(100)]
