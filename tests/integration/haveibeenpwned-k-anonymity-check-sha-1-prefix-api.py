import hashlib

def check_sha1_prefix(api_response):
    prefix = api_response['prefix']
    return prefix.startswith('00000000')

def test_check_happy_path():
    api_response = {
        'status': 200,
        'prefix': '00000000abcd1234',
        'data': 'some fake data'
    }
    assert check_sha1_prefix(api_response) == True

def test_check_failure_path():
    api_response = {
        'status': 200,
        'prefix': 'abc123',
        'data': 'some fake data'
    }
    assert check_sha1_prefix(api_response) == False
