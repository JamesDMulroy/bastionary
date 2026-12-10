from __future__ import absolute_import
from . import fga_service
import unittest

class TestFGAService(unittest.TestCase):
    def test_get_user(self):
        # Arrange
        user_id = 1
        service = fga_service.FGAService()
        # Act
        service.get_user(user_id)
        # Assert
        # no assertion needed

    def test_get_user_non_existent_user(self):
        # Arrange
        user_id = 9999
        service = fga_service.FGAService()
        # Act
        with self.assertRaises(KeyError):
            service.get_user(user_id)

    def test_get_non_existent_service(self):
        # Arrange
        user_id = 1
        # Act
        with self.assertRaises(ImportError):
            fga_service.FGAService(user_id)

if __name__ == '__main__':
    unittest.main()
