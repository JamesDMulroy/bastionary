# -*- coding: utf-8 -*-

import numpy as np

def create_data():
    return {
        "data": np.random.rand(4, 4),
        "target": np.random.randint(0, 2, 4)
    }

def create_batch():
    return [create_data() for _ in range(10)]

def create_batches(num_batches):
    return [create_batch() for _ in range(num_batches)]

def get_data(batch_id):
    return create_batch()[batch_id]

def get_data_shape():
    data = create_batch()
    return data['data'].shape, data['target'].shape

def create_broken_data():
    return {
        "data": np.random.rand(4, 4),
        "target": np.random.rand(3, 4)
    }

def create_broken_batch():
    return [create_broken_data() for _ in range(10)]
