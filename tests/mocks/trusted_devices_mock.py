# -*- coding: utf-8 -*-

import numpy as np

def _create_bastionary_data(device_id, timestamp, data):
    return {
        'device_id': device_id,
        'timestamp': timestamp,
        'data': data
    }

def create_bastionary_device(id='device-1', data=np.random.rand(10)):
    return _create_bastionary_data(id, 123456, data)

def create_bastionary_device_data(device_id, data=np.random.rand(10)):
    return _create_bastionary_data(device_id, 123456, data)

def create_bastionary_device_with_timestamp(device_id='device-1', timestamp=123456, data=np.random.rand(10)):
    return _create_bastionary_data(device_id, timestamp, data)

def create_bastionary_device_data_with_timestamp(device_id='device-1', timestamp=123456, data=np.random.rand(10)):
    return _create_bastionary_data(device_id, timestamp, data)

def create_bastionary_device_with_data(device_id='device-1', data=np.random.rand(10)):
    return _create_bastionary_data(device_id, 123456, data)

def create_bastionary_data_with_device_id(device_id='device-1', data=np.random.rand(10), timestamp=123456):
    return _create_bastionary_data(device_id, timestamp, data)
