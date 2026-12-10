"""Test aliases must resolve to the modules used by the production entrypoint.
covers: BAS-001 BAS-028
"""
import importlib
from pathlib import Path

import pytest

ROOT=Path(__file__).resolve().parents[2]


@pytest.mark.parametrize('module_name',[
    'main','config','database','services.auth','services.social_auth',
    'utils.security','routers.auth',
])
def test_unqualified_import_is_the_production_root_module(module_name):
    # covers: BAS-001 BAS-028
    module=importlib.import_module(module_name)
    expected=ROOT/(module_name.replace('.','/')+'.py')
    assert Path(module.__file__).resolve()==expected.resolve(), 'A retained app copy shadows the production module under test'
