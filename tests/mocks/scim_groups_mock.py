from __future__ import absolute_import, division, print_function, unicode_literals
import numpy as np
import os
import scipy
import scipy.sparse as ssp
import scipy.sparse.linalg as spla
import scipy.stats as stats
import scipy.special as special
import scipy.sparse.linalg as spla
from scipy import special
from scipy import stats

# Mock factory for scim_groups module

def mock_data(num=10, size=100):
    return np.random.rand(num, size)

def mock_group(num=10, size=100):
    return np.random.rand(num, size)

def mock_groups(num=10, size=100):
    groups = []
    for i in range(num):
        groups.append(mock_group(size))
    return np.array(groups)

def mock_bastion_data(num=10, size=100):
    data = []
    for i in range(num):
        data.append([i, i*2, i*3])
    return np.array(data)

def mock_bastion_groups(num_groups=10, num_points=100):
    return np.random.rand(num_groups, num_points)

def mock_bastion_group(num_points=100):
    return np.random.rand(num_points)

def mock_bastion_binned_data(num_groups=10, num_points=100, num_bins=10):
    group_data = []
    for i in range(num_groups):
        group_data.append(np.random.binomial(3, num_points))
    return np.array(group_data)

def mock_bastion_binned_groups(num_groups=10, num_points=100, num_bins=10):
    return np.random.rand(num_groups, num_bins, num_points)

def mock_bastion_binned_group(num_points=100, num_bins=10):
    return np.random.randint(0, num_bins, size=num_points)

def mock_bastion_group_data(num_points=100, num_bins=10):
    return np.random.randint(0, num_bins, size=num_points)

def mock_bastion_binned_array(num_points=100, num_bins=10):
    return np.random.randint(0, num_bins, size=num_points)

def mock_bastion_binned_array_2d(num_points=100, num_bins=10):
    return np.random.randint(0, num_bins, size=(num_points, num_bins))
