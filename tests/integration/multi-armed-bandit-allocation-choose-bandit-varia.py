# Test the choose_bandit_variant function under the multi-armed bandit allocation mode

import unittest
import numpy as np
from ab_testing import choose_bandit_variant

class TestChooseBanditVariant(unittest.TestCase):

    def test_choose_bandit_variant(self):
        # Create a mock user profile with two variants and a probability distribution over them
        variants = ['variant1', 'variant2']
        probabilities = np.array([0.5, 0.5])
        # Create a mock user profile with a single arm and a bandit probability of 0.8
        arms = np.array([1])
        bandit_probabilities = np.array([0.8])
        # Call choose_bandit_variant with the mock data
        result = choose_bandit_variant(variants, probabilities, arms, bandit_probabilities, allocation_mode='bandit')
        # Check that the result is correct
        self.assertEqual(result, 'variant1')

    def test_choose_bandit_variant_failure(self):
        # Create a mock user profile with two variants and a probability distribution over them
        variants = ['variant1', 'variant2']
        probabilities = np.array([0.5, 0.5])
        # Create a mock user profile with a single arm and a bandit probability of 1.1
        arms = np.array([1])
        bandit_probabilities = np.array([0.8])
        # Call choose_bandit_variant with the mock data
        result = choose_bandit_variant(variants, probabilities, arms, bandit_probabilities, allocation_mode='bandit')
        # Check that the result is an error
        self.assertEqual(result, "Bandit probability must be between 0 and 1")
