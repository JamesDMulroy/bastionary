from __future__ import print_function

import unittest
from app.commandsdefinitions import Command

class TestServiceStartStackCommandTestCases:
    def test_service_start_stack_success(self):
        command = Command('start_stack', {'stack_name': 'example-stack'})
        result = command.execute()
        print(result)

    def test_service_start_stack_invalid_stack_name(self):
        command = Command('start_stack', {'stack_name': 'invalid-stack'})
        result = command.execute()
        assert result['error'] != None

if __name__ == '__main__':
    suite = unittest.TestLoader().loadTestsFromModule('TestServiceStartStackCommandTestCases')
    unittest.main(defaultTestRunner=unittest.TextTestRunner())
