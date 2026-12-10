# -*- coding: utf-8 -*-

from unittest import TestCase

from app import create_test_app

class TestNetwork(TestCase):
    def test_delete(self):
        # Given: create a new app
        app = create_test_app()

        # Given: create a new network
        net = app.get_network('test_network')

        # When: delete the network
        with app.get_context() as ctx:
            with app.transaction() as t:
                with app.get_networks() as nets:
                    net_id = nets[0].id
                    nets.delete(net_id)

        # Then: network should be gone
        with app.get_context() as ctx:
            with app.transaction() as t:
                self.assertEqual(app.get_networks(), [])

class TestNetworkDeleteFailure(TestNetwork):
    def test_delete_non_existent_network(self):
        # Given: create a new app
        app = create_test_app()

        # When: try to delete a non-existent network
        with app.get_context() as ctx:
            with app.transaction() as t:
                with self.assertRaises(Exception):
                    app.get_networks().delete('non-existent-network')

        # Then: raises an exception
        pass
