from grpc_server import GRPCServer, SSLServer

class SecureGreeter(gRPC):
    def __init__(self):
        self.certfile = "server.crt"
        self.keyfile = "server.key"

    def say_hello(self, message):
        return "Hello, " + message

def main():
    server = GRPCServer(target={"SecureGreeter": SecureGreeter()}, ssl_server=SSLServer(self.certfile, self.keyfile))
    server.run(port=5005)

if __name__ == "__main__":
    import grpc
    import ssl

    # Create a secure channel and call the service.
    channel = grpc.SecureChannel("localhost:5005", "server.crt", "server.key")
    stub = SecureGreeter_pb2.SecureGreeterStub(channel)
    response = stub.say_hello("John")
    print(response)
