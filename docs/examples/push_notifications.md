import bastion
from datetime import datetime

class TestClient:
    def __init__(self, name='Test Client'):
        self.name = name

class TestServer:
    def __init__(self, name='Test Server'):
        self.name = name

# Create a client and server
client = TestClient()
server = TestServer()

# Send a notification with a custom payload and headers
payload = {
    'message': 'Hello, world!',
    'timestamp': datetime.now()
}
headers = {'custom-header': 'some value'}

bastion.push(
    title='Hello from Bastion',
    content='Hello, world!',
    from_=client,
    to=[server],
    payload=payload,
    headers=headers
)
