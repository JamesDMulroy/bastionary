from unittest import TestCase

class TestSocialAuth(TestCase):
    def test_success_redirect(self):
        client = Client()
        response = client.get('/apple')
        self.assertEqual(response.url, 'http://localhost:8000/apple?code=12345')
        self.assertEqual(response.headers['Location'], 'http://localhost:8000/apple/callback')

    def test_failure_invalid_formbody(self):
        client = Client()
        response = client.post('/apple', data={'form_body': '{"invalid": "json"}'})
        self.assertEqual(response.status_code, 400)

    def test_form_body_missing_user_field(self):
        client = Client()
        response = client.post('/apple', data={'form_body': '{"name": "test"}'})
        self.assertEqual(response.status_code, 400)
