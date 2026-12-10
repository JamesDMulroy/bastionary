from __future__ import unicode_literals
import os
import subprocess
import unittest
import tempfile
import time
import numpy as np

class TestServiceStart:
    def test_start(self):
        with tempfile.NamedTemporaryDirectory() as d:
            os.chdir(d)
            # Create a simple service to test
            open('service.py', 'w').write('''
                import time
                import logging

                def start():
                    logging.info('service is running')

                def stop():
                    logging.info('service is stopping')

                def main():
                    start()

                if __name__ == '__main__':
                    main()

            ''')
            # Start the service
            p = subprocess.Popen(['python', 'service.py'])
            # Get the process id
            pid = p.pid
            # Wait for the service to log something
            time.sleep(0.1)
            # Test that the service is running
            assert os.path.exists('service.log')
            # Test that we can stop the service
            p.kill()
            # Test that the service is dead
            assert not os.path.exists('service.log')

class TestServiceStartFailure:
    def test_start_failure(self):
        with tempfile.NamedTemporaryDirectory() as d:
            os.chdir(d)
            # Make the service fail
            open('service.py', 'w').write('''
                import time
                import logging

                def start():
                    raise Exception('service is failing')

                def stop():
                    logging.info('service is stopping')

                def main():
                    start()

                if __name__ == '__main__':
                    main()

            ''')
            # Start the service
            p = subprocess.Popen(['python', 'service.py'])
            # Get the process id
            pid = p.pid
            # Wait for the service to log something
            time.sleep(0.1)
            # Test that the service is not running
            assert not os.path.exists('service.log')
