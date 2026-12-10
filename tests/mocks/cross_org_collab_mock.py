"""
# Mock factory for Cross Org Collab module
from collections import defaultdict

def mock_factory(name, data):
    def _mock_borg_collab_factory(name, data):
        return {name: data}
    return _mock_borg_collab_factory

def mock_get_borg_collab(name):
    return mock_factory(name, {"id": 1, "type": "test-type", "data": "test-data"})

def mock_get_borg_collab_list():
    return [mock_get_borg_collab("test-borg-collab-1"), mock_get_borg_collab("test-borg-collab-2")]

def mock_create_borg_collab(name, data):
    return mock_factory(name, data)

def mock_update_borg_collab(name, data):
    return mock_create_borg_collab(name, data)

def mock_delete_borg_collab(name):
    pass

def mock_get_borg_collab_by_name(name):
    return mock_factory(name, {"id": 1, "type": "test-type", "data": "test-data"})

def mock_get_borg_collab_by_id(id):
    return mock_factory("test-borg-collab-1", {"id": 1, "type": "test-type", "data": "test-data"})

def mock_get_all_borg_collabs():
    return [mock_get_borg_collab("test-borg-collab-1"), mock_get_borg_collab("test-borg-collab-2")]

def mock_borg_collab_helper(name, data):
    return mock_factory(name, data)

def mock_get_borg_collab_helper(name):
    return mock_borg_collab_helper(name, {"id": 1, "type": "test-type", "data": "test-data"})

def mock_get_borg_collab_helper_list():
    return [mock_get_borg_collab_helper("test-borg-collab-1"), mock_get_borg_collab_helper("test-borg-collab-2")]

def mock_borg_collab_factory(name, data):
    return mock_factory(name, data)
"""
