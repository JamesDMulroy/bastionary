from testlib import unittest
from unittest import TestCase
from app.commands.definitions import deploy_bastion

class TestDeployBastion(TestCase):
    def test_success(self):
        # Test that we can deploy bastion and get the expected output
        output = deploy_bastion()
        self.assertEqual(output, 'DEPLOYMENT SUCCESS')

    def test_error(self):
        # Test that an error raises when the output is not as expected
        output = deploy_bastion()
        self.assertNotEqual(output, 'DEPLOYMENT SUCCESS')

        # Check the output of the error message
        self.assertIn('Error: Deployment failed', output)
