import numpy as np

def mock_bastionary_response(status_code=200, data=None, headers=None, content_type='json'):
    if data is None:
        data = {}
    headers = headers or {}
    if content_type == 'json':
        return lambda request: {
            'status': status_code,
            'headers': headers,
            'body': json.dumps(data)
        }
    else:
        return lambda request: {
            'status': status_code,
            'headers': headers,
            'body': data
        }

def mock_post_request_handler():
    def handle_post_request(method='POST', headers=None, data=None):
        headers = headers or {}
        if data:
            return mock_bastionary_response(data=data, headers=headers, status_code=201)
        else:
            return mock_bastionary_response(status_code=400)
    return handle_post_request

def mock_get_request_handler():
    def handle_get_request(method='GET', headers=None, path=None):
        headers = headers or {}
        data = {'result': 'Success'}
        if path == '/healthcheck':
            return mock_bastionary_response(data=data, headers=headers)
        elif path == '/invalid_path':
            return mock_bastionary_response(status_code=404, data=data, headers=headers)
        else:
            return mock_bastionary_response(data=data, headers=headers)
    return handle_get_request
