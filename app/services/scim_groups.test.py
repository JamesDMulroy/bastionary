"""
import pytest
from typing import NamedTuple
from scim_groups import ScimGroup, ScimGroups

def test_happy_path():
    group1 = ScimGroup(name='test_group1', description='test description')
    assert group1.name == 'test_group1'
    assert group1.description == 'test description'

    group2 = ScimGroup(name='test_group2', description='test description2')
    assert group2.name == 'test_group2'
    assert group2.description == 'test description2'

    groups = ScimGroups()
    groups.append(group1)
    groups.append(group2)
    assert len(groups.all()) == 2

    # Edge case 1: empty group
    empty_group = ScimGroup(name='')
    assert empty_group.name == ''

    # Edge case 2: no name
    no_name_group = ScimGroup(description='test description')
    assert no_name_group.name == ''

    def test_scim_groups():
        groups = ScimGroups()
        assert len(groups.all()) == 0

    @pytest.mark.parametrize('name', ['', '123'])
    def test_scim_groups_name_empty_or_not_string(name):
        with pytest.raises(ValueError):
            ScimGroup(name=name, description='test description')

    @pytest.mark.parametrize('description', ['a', 'b', 'c'])
    def test_scim_groups_description_empty_or_not_string(description):
        with pytest.raises(ValueError):
            ScimGroup(name='test_group', description=description)
"""
