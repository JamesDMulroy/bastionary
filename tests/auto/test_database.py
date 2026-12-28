import inspect

import database


def test_database_attributes():
    assert hasattr(database, 'Base')
    assert hasattr(database, 'engine')
    assert hasattr(database, 'async_session')
    assert hasattr(database, 'get_db')
    assert hasattr(database, 'init_db')

def test_base_is_class():
    assert inspect.isclass(database.Base)

def test_get_db_is_async_generator():
    assert inspect.isasyncgenfunction(database.get_db)

def test_init_db_is_coroutine():
    assert inspect.iscoroutinefunction(database.init_db)
