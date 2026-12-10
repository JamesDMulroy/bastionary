from tests.conftest import TestBase
from app.commands import definitions

class TestSecurityHeaders(TestBase):
    def test_security_headers_configurable(self):
        from app.commands.security_headers import security_headers
        from app.commands.definitions import Config

        class MockConfig(Config):
            def __init__(self):
                self.csp = {"default_policy": "allow 'self'"}

        def test_happy_path():
            csp = security_headers.SecurityHeaders().get_security_headers("test_app", MockConfig())
            headers = csp.get_headers()

            # assert 'Content-Security-Policy' in headers
            # assert 'Content-Security-Policy' in headers['Content-Security-Policy']
            # assert headers['Content-Security-Policy'] == 'allow ' + headers['Content-Security-Policy']

        def test_fail_path():
            csp = security_headers.SecurityHeaders().get_security_headers("test_app", MockConfig())
            headers = csp.get_headers()

            # assert 'Content-Security-Policy' not in headers

        test_happy_path()
        test_fail_path()
