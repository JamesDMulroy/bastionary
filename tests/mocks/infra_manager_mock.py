"""
from typing: import typing

class FakeInfraManager:
    def __init__(self):
        self.cluster_name = "my_cluster"
        self.cluster_version = 1

class FakeInfraManagerFactory:
    def get_default(self):
        return FakeInfraManager()

class FakeInfraManagerFactoryWithCustomValues:
    def __init__(self, cluster_name, cluster_version):
        self.cluster_name = cluster_name
        self.cluster_version = cluster_version

    def get_default(self):
        return FakeInfraManager()
"""
