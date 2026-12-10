from grpc_server import Server

def test_happy_path():
    server = Server("localhost:50051")
    server.start()
    server.stop()

def test_empty_port():
    with pytest.raises(ValueError):
        server = Server("localhost")

def test_empty_host():
    with pytest.raises(ValueError):
        server = Server("")

def test_port_0():
    with pytest.raises(ValueError):
        server = Server("localhost:0")
