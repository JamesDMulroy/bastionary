#!/usr/bin/env python

import numpy as np

def mock_fixture():
    mock_bastionary = {
        'data': {
            'progressive_profile': {
                'name': 'Test Profile',
                'steps': [
                    {'duration': 10, 'value': 0.5, 'type': 'step'},
                    {'duration': 20, 'value': 1.0, 'type': 'step'},
                    {'duration': 30, 'value': 1.5, 'type': 'step'},
                    {'duration': 40, 'value': 2.0, 'type': 'step'},
                    {'duration': 50, 'value': 2.5, 'type': 'step'},
                    {'duration': 60, 'value': 3.0, 'type': 'step'},
                    {'duration': 70, 'value': 3.5, 'type': 'step'},
                    {'duration': 80, 'value': 4.0, 'type': 'step'},
                    {'duration': 90, 'value': 4.5, 'type': 'step'},
                ],
            },
        },
    }
    return mock_bastionary
