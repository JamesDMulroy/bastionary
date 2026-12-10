from flow_engine import *
import numpy as np
import torch

def get_benchmark_data(num_samples=100000, num_features=10):
    return np.random.rand(num_samples, num_features)

def get_random_model():
    return torch.nn.Linear(10, 1)

def get_realistic_model():
    return torch.nn.Sequential(
        torch.nn.Linear(10, 50),
        torch.nn.ReLU(),
        torch.nn.Linear(50, 1)
    )
