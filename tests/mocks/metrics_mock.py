#!/usr/bin/env # This is a mock factory for the Bastionary module `metrics`.
# It exports factory functions for producing realistic test fixtures.

from __future__ import absolute_import, division, print_function, unicode_literals
import numpy as np
import torch
from typing import Dict, List, Tuple

class Metric:
    def __init__(self, name: str, value: float, unit: str):
        self.name = name
        self.value = value
        self.unit = unit

class MetricFactory:
    def __init__(self):
        pass

    def metric(self, name: str, value: float, unit: str) -> Metric:
        return Metric(name, value, unit)

    def metrics(self, names: List[str], values: List[float], units: List[str]) -> List[Metric]:
        return [self.metric(name, value, unit) for name, value, unit in zip(names, values, units)]

    def metrics_dict(self, metrics: Dict[str, float], units: List[str]) -> List[Metric]:
        return [self.metric(name, value, unit) for name, value, unit in zip(metrics.keys(), metrics.values(), units)]

def test_metric():
    factory = MetricFactory()
    metric1 = factory.metric('accuracy', 0.9, '%')
    metric2 = factory.metric('f1', 0.8, '')
    metric3 = factory.metric('loss', 0.2, 'MSE')
    print(metric1.name, metric1.value, metric1.unit)
    print(metric2.name, metric2.value, metric2.unit)
    print(metric3.name, metric3.value, metric3.unit)

    metrics = factory.metrics(['accuracy', 'f1', 'loss'], [0.9, 0.8, 0.2], ['%', '', 'MSE'])
    for metric in metrics:
        print(metric.name, metric.value, metric.unit)

    metrics_dict = factory.metrics_dict({'accuracy': 0.9, 'f1': 0.8}, ['%'])
    for metric in metrics_dict:
        print(metric.name, metric.value, metric.unit)

class ListOfTuples:
    def __init__(self, lst: List[str], lst2: List[float], lst3: List[str]):
        self.lst = lst
        self.lst2 = lst2
        self.lst3 = lst3

def test_list_of_tuples():
    factory = MetricFactory()
    list1 = factory.list_of_tuples(['a', 'b', 'c'], [1.0, 2.0, 3.0], ['A', 'B', 'C'])
    print(list1.lst)
    print(list1.lst2)
    print(list1.lst3)
