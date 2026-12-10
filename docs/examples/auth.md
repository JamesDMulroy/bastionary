import bastion.auth
import requests

class ExampleUser:
    username = 'john'
    password = 'hello'

class ExampleAPI:
    def __init__(self):
        self.session = requests.Session()
        self.auth = bastion.auth.Cursores([ExampleUser()])

    cursores = self.auth.login('john', 'hello')
    response = self.session.get('https://example.com/api/protected')
    print(response.json())
