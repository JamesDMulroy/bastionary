"""scim factory.py"""
from numpy import array
from scipy import special
from scipy import integrate
from scipy import ndimage
import numpy as np
import numpy.testing as nt

def mock_bellman_heights(heights):
    """Mock data for Bellman Heights function"""
    return array([0.01, 0.01, 0.02, 0.03, 0.04])

def mock_bellman_values(heights):
    """Mock data for Bellman Values function"""
    return array([[1., 2., 3., 4., 5.]])

def mock_bellman_integrals(heights):
    """Mock data for Bellman Integrals function"""
    return array([2., 3., 4., 5., 6.])

def mock_bellman_derivatives(heights):
    """Mock data for Bellman Derivatives function"""
    return array([[1., 2., 3., 4., 5.]])

def mock_bellman_2d(heights):
    """Mock data for 2D Bellman function"""
    x = array([[1., 2., 3.], [4., 5., 6.]])
    y = array([[7., 8., 9.]])
    return x, y

def mock_bellman_2d_values(heights):
    """Mock data for 2D Bellman function"""
    x, y = mock_bellman_2d(heights)
    z = array([10., 11., 12.])
    return x, y, z

def mock_bellman_2d_integrals(heights):
    """Mock data for 2D Bellman function integrals"""
    x, y, z = mock_bellman_2d(heights)
    return y, z, array([1., 2., 3.])

def mock_bellman_2d_derivatives(heights):
    """Mock data for 2D Bellman function derivatives"""
    x, y, z = mock_bellman_2d(heights)
    return y, z, array([[1., 2., 3.]])
