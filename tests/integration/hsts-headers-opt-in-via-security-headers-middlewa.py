from app.test import IntegrationTestCase

class TestHSTSHeaders(IntegrationTestCase):
    def test_security_headers(self):
        # Create a request with a known referrer
        r = self.client.get('/')
        r.raise_for_status()
        assert r.headers['x-frames-option'] == 'SAME'
        assert r.headers['strict-transport-security'] == 'max-age=315360000'
        assert r.headers['content-security-policy'] == "max-age=3600; report-uri=/report"
        # Check that the header was injected by the middleware
        assert self.app.config['SECURITY_HEADERS'] == 'on'
        # Try turning it off, and check that the headers are gone
        self.app.config['SECURITY_HEADERS'] = 'off'
        r = self.client.get('/')
        assert 'x-frames-option' not in r.headers
        assert 'strict-transport-security' not in r.headers
        assert 'content-security-policy' not in r.headers

    def test_security_headers_disabled(self):
        # Turn off the security headers feature
        self.app.config['SECURITY_HEADERS'] = 'off'
        # Try to access the site without the headers and get a 400 error
        r = self.client.get('/')
        r.raise_for_status()
        # Check that the headers were not injected
        assert 'x-frames-option' not in r.headers
        assert 'strict-transport-security' not in r.headers
        assert 'content-security-policy' not in r.headers
