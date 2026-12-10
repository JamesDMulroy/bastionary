# -*- coding: utf-8 -*-
from __future__ import absolute_import
import json
import unittest
from flask import json as json_
import app.routers.xacml_eval

class TestXacmlEvalRouters(unittest.TestCase):

    def test_xacml_eval_status(self):
        from app import create_app, test_client
        from app.routers.xacml_eval import XacmlEvalAPI

        test_client = test_client()
        with test_client.get('/api/xacml-eval/status', follow_redirects=False, content_type='application/json'):
            response = test_client.get_response()
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json.get('status'), 'OK')

    def test_xacml_eval_status_not_found(self):
        from app import create_app, test_client
        app = create_app()
        with app.test_request_context():
            with test_client.get('/api/xacml-eval/status', follow_redirects=False, content_type='application/json') as response:
                self.assertEqual(response.status_code, 404)

if __name__ == '__main__':
    unittest.main()
