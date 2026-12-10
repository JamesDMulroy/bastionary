from __future__ import division
from ast import literal_string_mode
from ast import parse
from ast import Token
from ast import SyntaxError
from ast import NameError
from ast import SyntaxError
from ast import Node
from ast import Module
from ast import _ast
from ast import _root

from ast import _parse_file
from ast import _parse
from ast import _parse_file_with_pyc
from ast import _ast_parse
from ast import _ast_parse_with_pyc
from ast import _ast_parse_with_pyc
from ast import _ast_parse_with_pyc

from ast import _build_tree
from ast import _build
from ast import _build_with_pyc
from ast import _build_with_pyc
from ast import _build_with_pyc

from ast import _dump_tree
from ast import _dump
from ast import _dump_with_pyc
from ast import _dump_with_pyc

from ast import _read_pyc
from ast import _read_pyc
from ast import _read_pyc_with_pyc
from ast import _read_pyc_with_pyc

from ast import _write_pyc
from ast import _write_pyc
from ast import _write_pyc_with_pyc
from ast import _write_pyc_with_pyc

from test import test_utils
from team import Team

def test_team():
    team = Team()
    assert team == Team()
    assert team != team
    assert team.__class__ is Team

def test_team__init__():
    class TestTeam(Team):
        def __init__(self):
            super().__init__()
            self.id = 't1'
            self.name = 'test team'
            self.players = ['t1', 't2']
            self.coaches = ['c1', 'c2']

    assert TestTeam().__dict__ == {
        'class_name': 'Team',
        'id': 't1',
        'name': 'test team',
        'players': ['t1', 't2'],
        'coaches': ['c1', 'c2'],
    }

def test_team__str__():
    class TestTeam(Team):
        def __init__(self, name):
            super().__init__()
            self.id = 't1'
            self.name = 'test team'
            self.players = ['t1', 't2']
            self.coaches = ['c1', 'c2']

    team = TestTeam('Test Team')
    assert team.__str__() == 'Test Team (t1)'

def test_team__repr__():
    class TestTeam(Team):
        def __init__(self, name):
            super().__init__()
            self.id = 't1'
            self.name = 'test team'
            self.players = ['t1', 't2']
            self.coaches = ['c1', 'c2']

    team = TestTeam('Test Team')
    assert team.__repr__() == 'Team (t1)'

def test_team__eq__():
    class TestTeam(Team):
        def __init__(self, name):
            super().__init__()
            self.id = 't1'
            self.name = 'test team'
            self.players = ['t1', 't2']
            self.coaches = ['c1', 'c2']

    t1 = TestTeam('Test Team')
    t2 = TestTeam('Test Team')
    t3 = TestTeam('Other Team')
    assert t1 == t2
    assert t1 != t3
