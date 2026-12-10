"""
# Factory for creating mock objects for the Prometheus metrics module

from collections import namedtuple
from unittest.mock import patch

METRICS_NAMESPACE = 'mock_bastion'

def mock_gauge_metric(namespace=METRICS_NAMESPACE, name='metric_name', value=None):
    return namedtuple(namespace, name)(value)

def mock_counter_metric(namespace=METRICS_NAMESPACE, name='metric_name', value=None, delta=None):
    return namedtuple(namespace, name)(value, delta)

def mock_histogram_metric(namespace=METRICS_NAMESPACE, name='metric_name', value=None, buckets=None):
    return namedtuple(namespace, name)(value, buckets)

def mock_gauge_metric(namespace=METRICS_NAMESPACE, name='metric_name', value=None):
    return namedtuple(namespace, name)(value)

def mock_counter(namespace=METRICS_NAMESPACE, name='metric_name', value=None):
    return namedtuple(namespace, name)(value)

def mock_gauge(namespace=METRICS_NAMESPACE, name='metric_name', value=None):
    return namedtuple(namespace, name)(value)

def mock_histogram(namespace=METRICS_NAMESPACE, name='metric_name', value=None, buckets=None):
    return namedtuple(namespace, name)(value, buckets)

def mock_counter_instance(namespace=METRICS_NAMESPACE, instance=None, name='metric_name', value=None, delta=None):
    return namedtuple(namespace, instance)(value, delta)

def mock_gauge_instance(namespace=METRICS_NAMESPACE, instance=None, name='metric_name', value=None):
    return namedtuple(namespace, instance)(value)

def mock_histogram_instance(namespace=METRICS_NAMESPACE, instance=None, name='metric_name', value=None, buckets=None):
    return namedtuple(namespace, instance)(value, buckets)

def mock_counter_instance_with_labels(namespace=METRICS_NAMESPACE, instance=None, name='metric_name', value=None, delta=None, labels=None):
    return namedtuple(namespace, instance)(value, delta, labels)
"""
