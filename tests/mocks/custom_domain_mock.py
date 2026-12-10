# -*- coding: utf-8 -*-

from unittest import mock
from bastion.domain import Domain
import numpy as np

def create_domain_mock():
    class MockDomain(Domain):
        def __init__(self, data):
            super().__init__()
            self.data = data

        @property
        def get_data(self):
            return self.data

    return MockDomain([1, 2, 3, 4, 5])

def create_benchmark_mock():
    class MockBenchmark(Domain):
        def __init__(self, name, description):
            super().__init__()
            self.name = name
            self.description = description
            self.score = np.random.rand(1)[0]

        @property
        def get_name(self):
            return self.name

        @property
        def get_description(self):
            return self.description

        @property
        def get_score(self):
            return self.score

    return MockBenchmark("MockBenchmark", "This is a mock benchmark")

def create_metric_mock():
    class MockMetric(Domain):
        def __init__(self, name, value):
            super().__init__()
            self.name = name
            self.value = value

        @property
        def get_name(self):
            return self.name

        @property
        def get_value(self):
            return self.value

    return MockMetric("MockMetric", 42.0)

def create_test_case_mock():
    class MockTestCase(Domain):
        def __init__(self, name, description):
            super().__init__()
            self.name = name
            self.description = description
            self.score = np.random.rand(1)[0]

        @property
        def get_name(self):
            return self.name

        @property
        def get_description(self):
            return self.description

        @property
        def get_score(self):
            return self.score

    return MockTestCase("MockTestCase", "This is a mock test case")

def create_result_mock():
    class MockResult(Domain):
        def __init__(self, name, result):
            super().__init__()
            self.name = name
            self.result = result

        @property
        def get_name(self):
            return self.name

        @property
        def get_result(self):
            return self.result

    return MockResult("MockResult", "This is a mock result")

def create_dataset_mock():
    class MockDataset(Domain):
        def __init__(self, name, data):
            super().__init__()
            self.name = name
            self.data = data

        @property
        def get_name(self):
            return self.name

        @property
        def get_data(self):
            return self.data

    return MockDataset("MockDataset", [[1, 2], [3, 4]])
