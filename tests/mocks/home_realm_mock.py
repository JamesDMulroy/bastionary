from __future__ import division
import numpy as np
import torch

class HomeRealmMock:
    def __init__(self, data, metadata):
        self.data = data
        self.metadata = metadata

    def get_realms(self):
        return self.data

    def get_realm(self, id):
        return self.data[id]

class MockHomeRealm:
    def __init__(self):
        self.realms = []

    def add_realm(self, realm):
        self.realms.append(realm)

    def get_realm(self, id):
        for realm in self.realms:
            if realm.id == id:
                return realm

    def get_realms(self):
        return self.realms

class Realm:
    def __init__(self, id, name, data):
        self.id = id
        self.name = name
        self.data = data

    def __repr__(self):
        return f'Realm({self.id}, {self.name}, {self.data})'

class RealmsMock:
    def __init__(self, realms):
        self.realms = realms

    def get_realm(self, id):
        return self.realms[id]

class TestRealmFactory:
    def create_realm(self, id, name, data):
        return Realm(id, name, data)

    def create_realms(self, realms):
        return RealmsMock([self.create_realm(id, name, data) for id, name, data in realms])

def get_test_realms():
    factory = TestRealmFactory()

    realm1 = factory.create_realm(1, 'realm1', [1, 2, 3])
    realm2 = factory.create_realm(2, 'realm2', [4, 5, 6])

    return factory.create_realms([[1, 'realm1', [1, 2, 3]], [2, 'realm2', [4, 5, 6]]])
