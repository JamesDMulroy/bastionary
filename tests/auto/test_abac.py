import inspect

from services.abac import check_condition, create_policy, evaluate_access


async def test_check_condition_ip_range():
    assert await check_condition({'ip_range': '192.168.0.0/24'}, {'ip': '192.168.0.5'}) is True

async def test_check_condition_ip_range_out_of_range():
    assert await check_condition({'ip_range': '192.168.0.0/24'}, {'ip': '10.0.0.1'}) is False

async def test_check_condition_roles_match():
    assert await check_condition({'roles': ['admin']}, {'user_roles': ['admin']}) is True

async def test_check_condition_roles_no_match():
    assert await check_condition({'roles': ['admin']}, {'user_roles': ['guest']}) is False

async def test_check_condition_min_auth_level_pass():
    assert await check_condition({'min_auth_level': 2}, {'auth_level': 3}) is True

async def test_check_condition_min_auth_level_fail():
    assert await check_condition({'min_auth_level': 2}, {'auth_level': 1}) is False

async def test_check_condition_empty():
    assert await check_condition({}, {}) is False

def test_create_policy_is_coroutine():
    assert inspect.iscoroutinefunction(create_policy)

def test_evaluate_access_is_coroutine():
    assert inspect.iscoroutinefunction(evaluate_access)

def test_create_policy_params():
    params = list(inspect.signature(create_policy).parameters)
    assert params == ['name', 'effect', 'resource', 'action', 'db', 'conditions', 'priority']

def test_evaluate_access_params():
    params = list(inspect.signature(evaluate_access).parameters)
    assert params == ['user_id', 'resource', 'action', 'context', 'db']
