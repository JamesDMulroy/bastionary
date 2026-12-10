from __future__ import absolute_import

import json
import os
import pytest
import numpy as np

from ..routers.analytics import AnalyticsDashboardAPI
from ..tests import get_test_config
from ..tests import run_test

def test_usage_analytics_dashboard_success():
    config = get_test_config()
    dashboard_api = AnalyticsDashboardAPI(config)
    dashboard_data = dashboard_api.get_usage_analytics()
    assert dashboard_data is not None
    assert isinstance(dashboard_data, dict)

def test_usage_analytics_dashboard_failure():
    config = get_test_config()
    dashboard_api = AnalyticsDashboardAPI(config)
    dashboard_data = dashboard_api.get_usage_analytics()
    assert dashboard_data is not None
    assert 'error' in dashboard_data
