#!/usr/bin/env python
from astropy import testing
from flask import Flask

app = Flask(__name__)

def test_qos_classifier_status_get_success():
    client = app.test_client()

    res = client.get('/api/qos-classifier/status')
    assert res.status_code == 200

def test_qos_classifier_status_get_no_auth():
    client = app.test_client()

    client.get('/api/qos-classifier/status', follow_redirects=False)
    assert client.status_code == 401

if __name__ == 'main':
    import unittest
    runner = unittest.main(argv=['-s'], exit=False)
