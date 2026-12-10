#!/usr/bin/env  # pytest
from flask import Flask, redirect, request, url_for
from flask_session import Session

app = Flask()
sess = Session()

def test_happy_path():
    client = Client(
        app=app,
        test_client=True,
        response_status=200
    )
    url = url_for('login', _external=True)
    resp = client.get(url)
    assert resp.status_code == 200
    assert sess.logged_in == True

def test_failure_path():
    client = Client(
        app=app,
        test_client=True,
        response_status=403
    )
    url = url_for('login', _external=True)
    resp = client.get(url)
    assert resp.status_code == 403
    assert sess.logged_in == False
