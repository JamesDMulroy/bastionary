from unittest import TestCase

class TestEdgeThrottle(TestCase):

    def test_edge_throttle_happy_path(self):
        import requests
        response = requests.get('http://localhost:8000/api/edge-throttle/status')
        self.assertEqual(response.status_code, 200)

    def test_edge_throttle_unreachable(self):
        import requests
        response = requests.get('http://localhost:8000/api/edge-throttle/status')
        self.assertGreaterEqual(response.status_code, 500)
