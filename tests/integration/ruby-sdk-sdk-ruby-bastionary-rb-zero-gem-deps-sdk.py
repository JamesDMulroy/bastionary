# -*- coding: utf-8 -*-

from sdk.types import *

def test_ruby_sdk():
    import os
    import json

    class TestRubySDK:
        def __init__(self):
            self.tempfile = '/tmp/ruby_sdk_test'
            with open(self.tempfile, 'w') as f:
                f.write('')

        def create_bastionary(self):
            # create dummy data
            data = {
                'name': 'test_name',
                'value': 123
            }

            # create bastionary json file
            with open(self.tempfile, 'w') as f:
                json.dump(data, f)

            # create bastionary ruby file
            with open(self.tempfile + '.rb', 'w') as f:
                f.write('# -*- coding: utf-8 -*-')
                f.write('require "binder"'
                )
                f.write('data = JSON.parse_file(%s)' % self.tempfile)
                f.write('puts data[:name]')
                f.write('\n')

        def test_run(self):
            from subprocess import run
            # Run ruby script and check output
            output = run(['ruby', self.tempfile + '.rb'], stdout=1, stderr=1)
            assert output.stdout == 'test_name\n'

        def test_run_fail(self):
            # Test that ruby SDK raises an error if no JSON file is found
            with open(self.tempfile + '.rb', 'w') as f:
                f.write('puts "nope"')
            with self.assertRaises(Exception):
                output = run(['ruby', self.tempfile + '.rb'], stdout=1, stderr=1)

        def cleanup(self):
            os.remove(self.tempfile)
            os.remove(self.tempfile + '.rb')

if __name__ == '__main__':
    test = TestRubySDK()
    test.create_bastionary()
    test.test_run()
    test.test_run_fail()
    test.cleanup()
