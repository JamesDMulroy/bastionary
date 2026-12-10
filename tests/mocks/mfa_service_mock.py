from mfa_service import models
import json
import numpy as np

def get_mock_model():
    model = models.Model()
    model.id = 1
    model.name = "my_model"
    model.description = "This is my model"
    return model

def get_model_factory():
    return lambda: [get_mock_model()]

def get_mock_model():
    model = get_mock_model()
    model.data = get_mock_data()
    return model

def get_mock_data():
    return np.random.rand(3, 3)
