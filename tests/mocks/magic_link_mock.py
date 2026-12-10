"""
# Mock factory for Bastionary module `magic_link`

import numpy as np
import pandas as pd
import scipy as sp
from scipy.stats import distributions
from typing import List, Dict, Any, Tuple

class MagicLinkMock:
    def __init__(self, data: Dict[Any, Any]):
        self.data = data

def mock_bastionary_magic_link() -> Dict[str, Any]:
    data = {
        'magic': {
            'type': 'string',
            'description': 'Magic Link',
            'value': np.random.rand(3, 4)
        },
        'other': {
            'type': 'integer',
            'description': 'Other',
            'value': np.random.randint(1, 10)
        }
    }
    return {'data': data}

def mock_bastionary_magic_link_error() -> Dict[str, Any]:
    data = {
        'magic': {
            'type': 'string',
            'description': 'Magic Link',
            'value': np.random.rand(3, 4)
        },
        'other': {
            'type': 'integer',
            'description': 'Other',
            'value': np.random.rand(3, 4)
        }
    }
    return {'data': data}
"""
