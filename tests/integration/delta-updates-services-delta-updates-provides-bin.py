# -*- coding: utf-8 -*-

import pytest
import os
import app.routers.delta_updates
import app.routers.sprint_router

def test_delta_updates_happy_path():
    assert os.path.exists(app.routers.delta_updates.DeltaUpdatesService().get_patch())

def test_delta_updates_fails():
    with pytest.raises(Exception):
        app.routers.sprint_router.SprintRouter(app.routers.delta_updates.DeltaUpdatesService()).patch_update()
