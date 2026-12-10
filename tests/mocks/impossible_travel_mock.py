"""
# Module: impossible_travel
# Factory for creating test fixtures for ImpossibleTravel module

import numpy as np

def factory():
    # Define a fixture factory function for the ImpossibleTravel class
    def fixture():
        return ImpossibleTravel(
            np.random.randint(0, 100),  # Start time
            np.random.randint(0, 100),  # End time
            np.random.choice(['city_a', 'city_b', 'city_c'])  # City name
        )

    return fixture

# Define a class for the ImpossibleTravel object
class ImpossibleTravel:
    def __init__(self, start_time, end_time, city):
        self.start_time = start_time
        self.end_time = end_time
        self.city = city
"""

from impossible_travel import ImpossibleTravel

class TestImpossibleTravel:
    def test_impossible_travel(self):
        # Create a fixture for the ImpossibleTravel object
        travel = factory()

        # Test if the object properties match the factory output
        assert travel.start_time >= 0
        assert travel.end_time > travel.start_time
        assert travel.city in ['city_a', 'city_b', 'city_c']
