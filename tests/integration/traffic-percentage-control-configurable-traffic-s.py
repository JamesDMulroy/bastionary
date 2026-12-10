from typing import List, Dict

from pytest import mark
import numpy as np

from app.commands import run_experiment
from tests.test_data import get_data
from tests.integration_helpers import mock_bastion, mock_config

class TestTrafficPercentageControl:
    def test_traffic_percentage_control_happy_path(self, mock_bastion, mock_config):
        traffic_percentage = 0.5
        config = mock_config(traffic_percentage=traffic_percentage)
        results = run_experiment('test_app', config)
        assert results['traffic_percentage'] == traffic_percentage

    def test_traffic_percentage_control_negative(self, mock_bastion, mock_config):
        traffic_percentage = -0.2
        config = mock_config(traffic_percentage=traffic_percentage)
        with pytest.raises(Exception):
            run_experiment('test_app', config)
