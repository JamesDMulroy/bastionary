from flask import Flask
from flask.testing import TestCase
from unittest.mock import patch
from unittest import TestSuite

app = Flask(__name__)

class TestAgentLifecycleStatus(TestCase):
    def test_agent_lifecycle_status_happy_path(self):
        with patch('app.routers.agent_lifecycle.get_status') as mock_get_status:
            mock_get_status.return_value = {'status': 'ok'}
            response = self.client.get('/api/agent-lifecycle/status')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json['status'], 'ok')

    def test_agent_lifecycle_status_failure_path(self):
        with patch('app.routers.petlifecycle.get_status') as mock_get_status:
            mock_get_status.return_value = {'status': 'failed'}
            response = self.client.get('/api/agent-lifecycle/status')
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json['status'], 'failed')

test_suite = TestSuite('AgentLifecycleStatus')
test_suite.addTest(TestAgentLifecycleStatus('test_agent_lifecycle_status_happy_path'))
test_suite.addTest(TestAgentLifecycleStatus('test_agent_lifecycle_status_failure_path'))
test_suite.run()
