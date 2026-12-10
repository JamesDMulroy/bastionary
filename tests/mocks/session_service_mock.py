from __future__ import absolute_import
from unittest import mock
import datetime
import uuid

def get_mock_session():
    return mock.Mock()

def get_mock_session_service():
    service = mock.Mock()
    service.sessions = {}
    service.sessions[u'1234567890'] = mock.Mock()
    service.sessions[u'1234567891'] = mock.Mock()
    return service

def get_mock_session_service_with_sessions():
    service = get_mock_session_service()
    service.create = mock.Mock()
    service.get = mock.Mock(return_value={'id': '1234567890'})
    return service

def get_mock_session_service_with_error():
    service = get_mock_session_service()
    service.get.side_effect = Exception('TestError: Session not found')

def get_mock_session_service_with_session():
    service = get_mock_session_service()
    service.get.return_value = {'id': '1234567890', 'date': datetime.datetime(2020, 1, 1, 0, 0, 0), 'user': 'user@example.com'}
    return service

def get_mock_session_service_with_multiple_sessions():
    service = get_mock_session_service()
    service.sessions[u'987654321'] = mock.Mock()
    service.get.side_effect = lambda x: service.sessions[x]
    return service

def get_mock_session_service_with_session_and_error():
    service = get_mock_session_service()
    service.get.side_effect = Exception('TestError: Session not found')

def get_mock_session_service_with_invalid_session():
    service = get_mock_session_service()
    service.get.side_effect = ValueError('Invalid session id')
    return service

def get_mock_session_service_with_invalid_date():
    service = get_mock_session_service()
    service.get.return_value = {'id': '1234567890', 'date': 'Invalid date'}
    return service

def get_mock_session_service_with_invalid_user():
    service = get_mock_session_service()
    service.get.return_value = {'id': '1234567890', 'user': 'Invalid user'}
    return service

def get_mock_session_service_with_multiple_users():
    service = get_mock_session_service()
    service.get.return_value = {'id': '1234567890', 'user': ['user1', 'user2']}
    return service
