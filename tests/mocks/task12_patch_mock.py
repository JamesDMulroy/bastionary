from __future__ import division

import numpy as np

def create_dataset():
    data = np.random.rand(100, 3)
    return data

def create_labels():
    labels = np.random.randint(2, size=100)
    return labels

def create_model():
    model = {
        'input_dim': 3,
        'output_dim': 2,
        'weights': np.random.randn(2, 3, 3),
        'bias': np.random.randn(2),
    }
    return model

def create_task():
    task = {
        'name': 'test_task',
        'input_dim': 3,
        'output_dim': 2,
        'data': create_dataset(),
        'labels': create_labels(),
    }
    return task
