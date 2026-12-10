import os
import unittest
import pytest

from app import middleware, redis

BASTION_REDIS_URL = 'redis://localhost:6379/0'

def test_check_tenant_quota():
    with unittest.mock.patch('app.middleware.redis.Redis'):
        middleware.RateLimit(
            tenant='tenant-123',
            redis_url=BASTION_REDIS_URL,
            max_requests=10,
            window=60,
            bucket_type='tenant',
            bucket_size=1,
            bucket_size_unit='minutes',
            bucket_fractions=1
        )._check_quota()

def test_set_tenant_override():
    with unittest.mock.patch('app.middleware.redis.Redis'):
        middleware.RateLimit(
            tenant='tenant-123',
            redis_url=BASTION_REDIS_URL,
            max_requests=10,
            window=60,
            bucket_type='tenant',
            bucket_size=1,
            bucket_size_unit='minutes',
            bucket_fractions=1
        ).set_tenant_override(True)

def test_check_tenant_quota_fails_when_rate_limit_exceeded():
    tenant = 'tenant-123'
    bucket_key = f'{tenant}:bucket'
    bucket_size = 10
    bucket_size_unit = 'minutes'
    bucket_fractions = 1

    _redis_client = redis.Redis(host='localhost', port=6379, db=0)

    _redis_client.set(bucket_key, 2, ex=bucket_size, nx=0)
    _redis_client.incr(bucket_key, 1)
    _redis_client.expireat(bucket_key, 1, ex=bucket_size, nx=0)
    _redis_client.expireat(bucket_key, 1, ex=bucket_size, nx=1)

    with pytest.raises(middleware.TenantQuotaExceeded):
        middleware.RateLimit(
            tenant=tenant,
            redis_url='redis://localhost:6379/0',
            max_requests=10,
            window=bucket_size,
            bucket_type='tenant',
            bucket_size=bucket_size,
            bucket_size_unit=bucket_size_unit,
            bucket_fractions=bucket_fractions
        )._check_quota()
