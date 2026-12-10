# -*- coding: utf-8 -*-

import pytest
import bastionary.prometheus_metrics as prometheus
from bastionary.prometheusMetrics import Counter
from numpy import random

def test_counter_increment():
    counter = Counter('test_counter', 'test_counter')
    counter.inc()
    assert counter.value() == 1
    counter.inc(5)
    assert counter.value() == 6

def test_counter_name():
    counter = Counter('test_counter', 'test_counter')
    counter.inc(0)
    assert counter.labels == []
    counter.inc(1, 'foo')
    assert counter.labels == ['foo']
    counter.inc(0, 'foo')
    assert counter.labels == ['foo']

def test_counter_labels():
    counter = Counter('test_counter', 'test_counter')
    counter.inc(1, 'foo', 'bar')
    assert counter.labels == ['foo', 'bar']
    counter.labels = ['baz', 'qux']
    assert counter.labels == ['baz', 'qux']
    counter.inc()
    assert counter.labels == []
