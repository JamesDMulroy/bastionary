# -*- coding: utf-8 -*-
import base64
import copy
import json
import logging
import pytest
import requests
import uuid

from unittest.mock import patch
from flask import Flask, _request_tearing, _RequestMetadata

from flask_bastion import Bastion

logging.basicConfig(level=logging.DEBUG)

class TestOIDCBackchannelLogout:
    def test_oidc_backchannel_logout_success(self):
        with patch('flask_bastion.utils.get_client_id'):
            with patch('flask_bastion.utils.get_client_secret'):
                with patch('flask_bastion.utils.get_client_id') as mock_get_client_id:
                    mock_get_client_id.return_value = 'test_client_id'
                    with patch('flask_bastion.utils.get_client_secret') as mock_get_client_secret:
                        mock_get_client_secret.return_value = 'test_client_secret'
                        with patch('flask_bastion.utils.get_session_id') as mock_get_session_id:
                            mock_get_session_id.return_value = 'test_session_id'
                            with patch('flask_bastion.utils.get_logout_uri') as mock_get_logout_uri:
                                mock_get_logout_uri.return_value = 'test_logout_uri'
                                client_id = 'test_client_id'
                                client_secret = 'test_client_secret'
                                session_id = 'test_session_id'
                                logout_uri = 'test_logout_uri'
                                app = Flask('test_app')
                                app.config['SECRET_KEY'] = 'test_secret_key'
                                with app.test_request_context(path='/oidc/backchannel-logout'):
                                    with patch.object(Bastion, '_request_tearing') as mock_request_tearing:
                                        mock_request_tearing.return_value = {'headers': {'Content-Type': 'application/x-www-form-urlencoded'}}
                                        with patch.object(Bastion, '_get_request_body') as mock_get_request_body:
                                            mock_get_request_body.return_value = {'client_id': client_id, 'client_secret': client_secret, 'session_id': session_id, 'logout_uri': logout_uri}
                                            bastion = Bastion(app)
                                            response = bastion._process_backchannel_logout_request()
                                            assert response.status_code == 200
                                            assert response.json == {}
                                    assert bastion._validate_logout_request(client_id, client_secret, session_id) == True

    def test_oidc_backchannel_logout_failure_invalid_client_id(self):
        with patch('flask_bastion.utils.get_client_id'):
            with patch('flask_bastion.utils.get_client_secret'):
                with patch('flask_bastion.utils.get_client_id') as mock_get_client_id:
                    mock_get_client_id.return_value = 'invalid_client_id'
                    with patch('flask_bastion.utils.get_client_secret') as mock_get_client_secret:
                        mock_get_client_secret.return_value = 'test_client_secret'
                        app = Flask('test_app')
                        app.config['SECRET_KEY'] = 'test_secret_key'
                        with app.test_request_context(path='/oidc/backchannel-logout'):
                            with patch.object(Bastion, '_request_tearing') as mock_request_tearing:
                                mock_request_tearing.return_value = {'headers': {'Content-Type': 'application/x-www-form-urlencoded'}}
                                bastion = Bastion(app)
                                response = bastion._process_backchannel_logout_request()
                                assert response.status_code == 401
                                assert response.json == {'error': 'invalid_client_id'}
