# -*- coding: utf-8 -*-
import os
import time
import pytest
import pg_stat_replication as psr
from cluster_health import check_pg_stat_replication, check_disk_usage, check_uptime, check_redis_sentinel

def test_cluster_health_happy_path():
    cluster_info = {
        'pg_stat_replication': 'online',
        'disk_usage': {'used': 0, 'total': 100},
        'uptime': 1,
        'redis_sentinel': False
    }
    assert check_pg_stat_replication(cluster_info) == 0
    assert check_disk_usage(cluster_info) == 0
    assert check_uptime(cluster_info) == 0
    assert check_redis_sentinel(cluster_info) == 0

def test_cluster_health_failure_path():
    cluster_info = {
        'pg_stat_replication': 'offline',
        'disk_usage': {'used': 100, 'total': 100},
        'uptime': 0,
        'redis_sentinel': False
    }
    assert check_pg_stat_replication(cluster_info) == 1
    assert check_disk_usage(cluster_info) == 1
    assert check_uptime(cluster_info) == 1
    assert check_redis_sentinel(cluster_info) == 1
