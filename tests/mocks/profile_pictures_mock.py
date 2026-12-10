"""
from dataclasses import dataclass
from itertools import chain
from collections import Counter

import torch
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import norm

from scipy import rand

@dataclass
class MockDataset:
    def __init__(self, shape: int, size: int) -> None:
        self.shape = shape
        self.size = size

    def __iter__(self):
        return chain(self.get_data())

    def get_data(self):
        return [i for i in range(self.shape * self.shape)]

@dataclass
class MockModel:
    def __init__(self, shape: int, size: int) -> None:
        self.shape = shape
        self.size = size

    def __iter__(self):
        return chain(self.get_data())

    def get_data(self):
        return [0] * (self.shape * self.shape)

def create_mock_dataset(size: int = 10, shape: int = 5) -> MockDataset:
    return MockDataset(size, shape)

def create_mock_model(size: int = 10, shape: int = 5) -> MockModel:
    return MockModel(size, shape)

def plot_data(data: list) -> None:
    plt.plot(data)
    plt.show()

def test_mock_dataset():
    dataset = create_mock_dataset(size=10, shape=5)
    data = list(dataset)
    print(Counter(data))
    plot_data(data)
    print(len(data))

def test_mock_model():
    model = create_mock_model(size=10, shape=5)
    data = list(model)
    print(Counter(data))
    plot_data(data)
    print(len(data))

def test_benchmark():
    # Create a large dataset with 1000 samples of 100 features
    dataset = create_mock_dataset(size=1000, shape=100)
    data = list(dataset)
    print(Counter(data))
    plot_data(data)
    print(len(data))

if __name__ == '__main__':
    test_benchmark()
    test_mock_dataset()
    test_mock_model()
"""
