# -*- coding: utf-8 -*-
import pytest
from datetime import datetime
from unittest.mock import patch
from bastion.model import ExperimentModel
from bastion.scheduling import scheduler

def test_experiment_status_success():
    model = ExperimentModel('test_experiment')
    assert model._experiment_status() == 'scheduled'

def test_experiment_status_invalid_status():
    model = ExperimentModel('test_experiment')
    with patch('bastion.scheduling.scheduler.get_status') as mock_get_status:
        mock_get_status.return_value = 'foo'
        assert model._experiment_status() == 'foo'
        assert mock_get_status.called_once()
