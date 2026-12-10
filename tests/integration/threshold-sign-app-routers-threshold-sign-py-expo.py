from flask import Flask, g
import json
import pytest
import requests
from unittest import mock
from app import db
from app.routers import threshold_sign

app = Flask(__name__)
app.config['TESTING'] = True

def test_happy_path():
    with app.test_client() as ac:
        resp = ac.get('/api/threshold-sign/status')
        assert resp.status_code == 200
        assert resp.json['status'] == 'ok'

def test_failure_path():
    with app.test_client() as ac:
        resp = ac.get('/api/threshold-sign/status')
        assert resp.status_code == 404

def test_db_connection():
    with app.test_client() as ac:
        resp = ac.get('/api/threshold-sign/status')
        assert resp.json['db_connected'] == True

def test_no_db_connection():
    with app.test_client() as ac:
        resp = ac.get('/api/threshold-sign/status')
        assert resp.json['db_connected'] == False

def test_sign_value():
    with app.test_client() as ac:
        resp = ac.get('/api/threshold-sign/status')
        assert resp.json['sign_value'] == True

def test_invalid_sign_value():
    with app.test_client() as ac:
        resp = ac.get('/api/threshold-sign/status')
        assert resp.json['sign_value'] == False
