import grpc_handlers
import grpc_pb2

class GreeterService(grpc_handlers.GRPCService):
    def __init__(self):
        super().__init__()
        self.hello_endpoint = self.add_endpoint('hello', self.hello_handler)

    def hello_handler(self, request):
        return 'Hello, %s!' % request.name

def main():
    # create a GreeterService instance
    service = GreeterService()

    # create a stub to test the service
    stub = grpc_handlers.Stub(service)

    # test the hello endpoint
    request = grpc_pb2.HelloRequest(name='John')
    response = stub.hello(request)
    print(response)
