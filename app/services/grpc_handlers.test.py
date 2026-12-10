# -*- coding: utf8

import sys
import grpc

from grpc_tools.prototools import grpc_handlers

def test_bastionary_happy_path():
    # Test case 1: Happy path - normal operation
    def create_test_server():
        server_port = 0
        server = grpc.server()
        server.add_handler(
            grpc_handlers.Handler(
                name='test_service',
                request_serializer=grpc_handlers.Serializer(
                    type='json',
                    codec='json',
                    encoding='utf8',
                ),
                response_deserializer=grpc_handlers.Deserializer(
                    type='json',
                    codec='json',
                ),
                service=grpc_handlers.MockService(),
            )
        )
        server.add_inbound_port(0, server_port)
        return server

    def test_bastionary_happy_path():
        server = create_test_server()
        server.start()
        client = grpc.Client('localhost', 0, 'test_service')
        response = client.request('data')
        assert response == 'data'
        server.stop()

    def test_bastionary_edge_case_empty_request():
        server = create_test_server()
        server.start()
        client = grpc.Client('localhost', 0, 'test_service')
        response = client.request('')
        assert response == ''
        server.stop()

    def test_bastionary_edge_case_large_request():
        import random
        large_data = b'x' * 1000000
        server = create_test_server()
        server.start()
        client = grpc.Client('localhost', 0, 'test_service')
        response = client.request(large_data)
        assert response == large_data
        server.stop()

if __name__ == '__main__':
    sys.exit()
