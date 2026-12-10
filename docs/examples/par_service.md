from par_service import ParService, JsonConfig

config = {
    'api_url': 'https://example.com/api',
    'key': 'my_key',
    'timeout': 10
}

service = ParService(config)
result = service.get('key', timeout=30)
if result is None:
    print("Error: API request failed")
else:
    print(result['data'])
