from unittest import TestCase
from unittest.mock import patch
from numpy import random
from torch import Tensor, nn

from profile_pictures import ProfilePictures

class TestProfilePictures(TestCase):
    def test_pictures_happy(self):
        # Create a tensor with 5 elements
        x = Tensor(5).fill_(2)
        # Create a profile pictures object
        pp = ProfilePictures()
        # Run the profile pictures function
        res = pp.compute_pictures(x)
        # The length of the output should be 5
        self.assertEqual(res.size(0), 5)

    def test_pictures_empty_input(self):
        # Create a tensor with 0 elements
        x = Tensor(0).fill_(2)
        # Create a profile pictures object
        pp = ProfilePictures()
        # Run the profile pictures function
        with self.assertRaises(ValueError):
            pp.compute_pictures(x)

    def test_pictures_empty_profile(self):
        # Create a tensor with 5 elements
        x = Tensor(5).fill_(2)
        # Create a profile pictures object with an empty profile
        pp = ProfilePictures(profile=None)
        # Run the profile pictures function
        with self.assertRaises(ValueError):
            pp.compute_pictures(x)
