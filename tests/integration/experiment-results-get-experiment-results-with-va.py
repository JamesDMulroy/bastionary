import pytest

from pathlib import Path
from typing import Dict, List

import numpy as np

from src.experiment import get_experiment_results
from src.experiment import VariantCounts, VariantEventTracker

@pytest.fixture
def experiment_data():
    return {
        "id": "exp1",
        "variant": "variant1",
        "results": [
            {"metric1": 1.0, "metric2": 2.0},
            {"metric1": 3.0, "metric2": 4.0}
        ]
    }

@pytest.fixture
def variant_counts():
    return VariantCounts()

@pytest.fixture
def variant_event_tracker():
    return VariantEventTracker()

def test_get_experiment_results_succeeds(experiment_data, variant_counts, variant_event_tracker):
    results = get_experiment_results(experiment_data, variant_counts, variant_event_tracker)
    assert len(results) == 2
    assert results[0].metric1 == 1.0
    assert results[0].metric2 == 2.0
    assert results[1].metric1 == 3.0
    assert results[1].metric2 == 4.0

def test_get_experiment_results_fails(experiment_data):
    with pytest.raises(ValueError):
        get_experiment_results(experiment_data, None, None)
