"""
Import-smoke regression tests. Guards against module-level import errors (e.g. the 2026-06-02 services/encryption.py ImportError) that break deploys while unit tests that skip the import path stay green.
"""

import pytest


def test_main_imports_cleanly():
    try:
        import main
    except Exception as e:
        pytest.fail(f"main failed to import: {e!r}")

    assert hasattr(main, "app")


def test_route_surface_floor():
    import main
    assert len(main.app.routes) >= 250, "route surface collapsed (billing-free open-source export: 279 routes on 2026-11-19)"
