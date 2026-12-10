# -*- coding: utf-8 -*-

# tests/test_product_stats.py

from __future__ import absolute_import

from .product_stats import ProductStats

def test_product_stats_happy_path():
    stats = ProductStats(1, 2, 3)
    assert stats.get_average_value() == 2
    assert stats.get_median_value() == 2
    assert stats.get_max_value() == 3
    assert stats.get_min_value() == 1

def test_product_stats_empty_list():
    stats = ProductStats()
    with pytest.raises(ZeroDivisionError):
        stats.get_average_value()

def test_product_stats_single_element_list():
    stats = ProductStats(1)
    assert stats.get_average_value() == 1
    assert stats.get_median_value() == 1
    assert stats.get_max_value() == 1
    assert stats.get_min_value() == 1
