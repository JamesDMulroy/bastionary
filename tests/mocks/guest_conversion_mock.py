from __future__ import absolute_import, division, print_function, unicode_literals

def guest_conversion_factory():
    import numpy as np

    def guest_factory():
        return {
            'guest1': 'Alice',
            'guest2': 'Bob',
            'guest3': np.array([1, 2, 3], dtype=np.int8)
        }

    def fixture():
        return guest_conversion_factory()

    return {'GuestConversion': fixture}
