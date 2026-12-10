# Importing required libraries
import numpy as np
import torch
from torch import Tensor
from typing import List, Tuple

# Defining factory functions for Tenant Isolation module
def make_tenant_isolation_input_data():
    # 2D matrix with 5x5 elements
    data: Tensor = torch.randn(5, 5)

    return data

def make_tenant_isolation_input_mask():
    # 2D mask with 5x5 elements, 3 possible values: 1, 0, 1 (for 1 in 3 elements)
    mask: Tensor = torch.randint(3, size=(5, 5))

    return mask

def make_tenant_isolation_output():
    # 2D tensor with 5x5 elements, all elements equal to 1
    output: Tensor = torch.ones(5, 5)

    return output

def make_tenant_isolation_expected_result():
    # 2D tensor with 5x5 elements, all elements equal to 1
    expected_result: Tensor = torch.ones(5, 5)

    return expected_result
