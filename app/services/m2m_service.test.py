# -*- coding: utf-8 -*-

"""m2m_service test file"""

import numpy as np
import pytest
from m2m_service import m2m_service

def test_m2m_service_happy_path():
    # Test a happy path for m2m_service
    data = np.array([[1, 2], [3, 4]])
    m2m_service_instance = m2m_service.M2MService(data)
    result = m2m_service_instance.get_m2m()
    assert result.shape == (2, 2)

def test_m2m_service_edge_case_empty():
    # Test an edge case where the input is empty
    data = np.array([])
    m2m_service_instance = m2m_service.M2MService(data)
    with pytest.raises(ValueError):
        m2m_service_instance.get_m2m()

def test_m2m_service_edge_case_non_numeric():
    # Test an edge case where the input contains non-numeric data
    data = np.array([[1, 'a'], [3, 4]])
    m2m_service_instance = m2m_service.M2MService(data)
    with pytest.raises(TypeError):
        m2m_service_instance.get_m2m()
